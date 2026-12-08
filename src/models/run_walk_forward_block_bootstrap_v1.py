from pathlib import Path
import json
import hashlib
import numpy as np
import pandas as pd

INPUT = Path('reports/model_experiments/walk_forward_v1/walk_forward_predictions.csv')
OUTPUT = Path('reports/model_experiments/walk_forward_bootstrap_v1')
BASELINE = 'Zero_Return'
METHODS = ['Training_Mean', 'Training_Median', 'Ridge', 'RandomForest', 'HistGradientBoosting']
BLOCK_LENGTH = 20
REPETITIONS = 5000
SEED = 20261208

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()

def metric_difference(actual, prediction, baseline_prediction):
    model_error = prediction - actual
    baseline_error = baseline_prediction - actual
    model_mae = np.mean(np.abs(model_error))
    baseline_mae = np.mean(np.abs(baseline_error))
    model_rmse = np.sqrt(np.mean(model_error ** 2))
    baseline_rmse = np.sqrt(np.mean(baseline_error ** 2))
    return np.array([
        model_mae - baseline_mae,
        model_rmse - baseline_rmse,
        (baseline_mae - model_mae) / baseline_mae * 100,
    ])

def main():
    print('=' * 78)
    print('PAIRED DATE-BLOCK BOOTSTRAP V1')
    print('=' * 78)
    if not INPUT.exists():
        raise FileNotFoundError(INPUT)
    if OUTPUT.exists():
        raise FileExistsError(f'Refusing to overwrite: {OUTPUT}')

    df = pd.read_csv(INPUT)
    required = ['Date', 'Ticker', 'Method', 'Actual_Return', 'Predicted_Return']
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f'Missing columns: {missing}')

    df['Date'] = pd.to_datetime(df['Date'])
    for col in ['Actual_Return', 'Predicted_Return']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    if df[required].isna().any().any():
        raise ValueError('Missing values in required fields.')
    if not np.isfinite(df[['Actual_Return', 'Predicted_Return']].to_numpy()).all():
        raise ValueError('Non-finite returns detected.')

    dates = sorted(df['Date'].unique())
    if len(dates) != 150:
        raise ValueError(f'Expected 150 unique dates, found {len(dates)}')
    expected_tickers = {'HDFCBANK', 'INFY', 'ITC', 'RELIANCE', 'TCS'}
    rng = np.random.default_rng(SEED)

    panels = {}
    for method in [BASELINE] + METHODS:
        subset = df[df['Method'] == method].copy()
        if subset.duplicated(['Date', 'Ticker']).any():
            raise ValueError(f'Duplicate date/ticker rows for {method}')
        panel = subset.pivot(index='Date', columns='Ticker', values=['Actual_Return', 'Predicted_Return'])
        panel = panel.reindex(index=dates, columns=pd.MultiIndex.from_product([['Actual_Return', 'Predicted_Return'], sorted(expected_tickers)]))
        if panel.isna().any().any():
            raise ValueError(f'Incomplete date/ticker panel for {method}')
        panels[method] = panel

    reference_actual = panels[BASELINE]['Actual_Return']
    for method in METHODS:
        actual_chk = panels[method]['Actual_Return']
        if not np.allclose(actual_chk.to_numpy(), reference_actual.to_numpy(), rtol=0, atol=1e-12):
            raise ValueError(f'Actual target mismatch for {method}')

    actual = reference_actual.to_numpy(dtype=float)
    baseline_prediction = panels[BASELINE]['Predicted_Return'].to_numpy(dtype=float)
    if not np.allclose(baseline_prediction, 0.0):
        raise ValueError('Zero_Return baseline is not zero.')

    n_dates = len(dates)
    n_blocks = int(np.ceil(n_dates / BLOCK_LENGTH))
    results = []

    print('Unique dates:', n_dates)
    print('Tickers:', len(expected_tickers))
    print('Block length:', BLOCK_LENGTH)
    print('Bootstrap repetitions:', REPETITIONS)

    for method in METHODS:
        prediction = panels[method]['Predicted_Return'].to_numpy(dtype=float)
        point = metric_difference(actual.flatten(), prediction.flatten(), baseline_prediction.flatten())
        bootstrap = np.empty((REPETITIONS, 3))

        for i in range(REPETITIONS):
            starts = rng.integers(0, n_dates, size=n_blocks)
            sampled_dates = []
            for start in starts:
                block = (start + np.arange(BLOCK_LENGTH)) % n_dates
                sampled_dates.extend(block.tolist())
            sampled_dates = np.asarray(sampled_dates[:n_dates], dtype=int)

            a = actual[sampled_dates].flatten()
            p = prediction[sampled_dates].flatten()
            b = baseline_prediction[sampled_dates].flatten()
            bootstrap[i] = metric_difference(a, p, b)

        labels = ['MAE_Difference', 'RMSE_Difference', 'MAE_Improvement_Pct']
        for j, label in enumerate(labels):
            lower, upper = np.percentile(bootstrap[:, j], [2.5, 97.5])
            results.append({
                'Method': method,
                'Metric': label,
                'Point_Estimate': point[j],
                'CI_95_Lower': lower,
                'CI_95_Upper': upper,
                'Bootstrap_Probability_Improvement': np.mean(bootstrap[:, 2] > 0),
                'Repetitions': REPETITIONS,
                'Block_Length_Dates': BLOCK_LENGTH,
            })

    result_df = pd.DataFrame(results)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    result_df.to_csv(OUTPUT / 'bootstrap_results.csv', index=False, float_format='%.10f')

    manifest = {
        'experiment': 'paired_date_block_bootstrap_v1',
        'input': str(INPUT),
        'input_sha256': sha256(INPUT),
        'unique_prediction_dates': n_dates,
        'tickers': sorted(expected_tickers),
        'methods': METHODS,
        'baseline': BASELINE,
        'block_length_dates': BLOCK_LENGTH,
        'repetitions': REPETITIONS,
        'seed': SEED,
        'resampling': 'circular_moving_block',
        'all_stocks_kept_together_by_date': True,
        'historical_test_used': False,
        'interpretation': 'Historical uncertainty analysis only; not prospective validation.'
    }
    with open(OUTPUT / 'bootstrap_manifest.json', 'w') as f:
        json.dump(manifest, f, indent=2)

    print()
    print('BOOTSTRAP RESULTS')
    print(result_df[['Method', 'Metric', 'Point_Estimate', 'CI_95_Lower', 'CI_95_Upper']].to_string(index=False))
    print()
    print('Saved:', OUTPUT)
    print('Status: PASS')

if __name__ == '__main__':
    main()
