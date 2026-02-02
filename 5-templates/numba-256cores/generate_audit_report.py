#!/usr/bin/env python
# -*- coding: utf-8 -*-

import json

# Read config file
with open('factor_config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

factors = config['layer1_base_factors']['factors']

# Calculate output columns for each factor
results = {}
total_columns = 0
factor_details = []

for factor_name, factor_config in factors.items():
    if 'periods' in factor_config['params']:
        periods = factor_config['params']['periods']
        outputs_per = factor_config.get('outputs_per_period', 1)
        num_columns = len(periods) * outputs_per
        results[factor_name] = {
            'type': 'periods',
            'periods': periods,
            'outputs_per_period': outputs_per,
            'num_periods': len(periods),
            'total_columns': num_columns,
            'outputs': factor_config.get('output_template', [])
        }
    elif 'configs' in factor_config['params']:
        configs = factor_config['params']['configs']
        outputs_per = factor_config.get('outputs_per_config', 1)
        num_columns = len(configs) * outputs_per
        results[factor_name] = {
            'type': 'configs',
            'configs': configs,
            'outputs_per_config': outputs_per,
            'num_configs': len(configs),
            'total_columns': num_columns,
            'outputs': factor_config.get('output_template', [])
        }
    else:
        # OBV special case
        num_columns = 1
        results[factor_name] = {
            'type': 'static',
            'total_columns': num_columns,
            'outputs': factor_config.get('output_template', [])
        }

    total_columns += results[factor_name]['total_columns']

# Generate detailed report
report_lines = []
report_lines.append("=" * 90)
report_lines.append("LAYER1 BASE FACTORS CONFIGURATION AUDIT REPORT")
report_lines.append("=" * 90)
report_lines.append("")
report_lines.append("Audit Date: 2026-01-31")
report_lines.append("Config File: C:\\Users\\Administrator\\.claude\\skills\\cta-quant\\5-templates\\numba-256cores\\factor_config.json")
report_lines.append("")
report_lines.append("=" * 90)
report_lines.append("FACTOR DETAIL LIST")
report_lines.append("=" * 90)
report_lines.append("")

for factor_name in sorted(results.keys()):
    result = results[factor_name]
    factor_details.append((factor_name, result['total_columns']))

    if result['type'] == 'periods':
        report_lines.append("{}:".format(factor_name))
        report_lines.append("  Type: Period-based factor")
        report_lines.append("  Periods: {}".format(result['periods']))
        report_lines.append("  Outputs per period: {}".format(result['outputs_per_period']))
        report_lines.append("  Calculation: {} periods x {} outputs/period = {} columns".format(
            result['num_periods'], result['outputs_per_period'], result['total_columns']))
        report_lines.append("  Output columns: {}".format(
            ', '.join(result['outputs']) if result['outputs'] else 'N/A'))

    elif result['type'] == 'configs':
        report_lines.append("{}:".format(factor_name))
        report_lines.append("  Type: Config-based factor")
        report_lines.append("  Number of configs: {}".format(result['num_configs']))
        for i, cfg in enumerate(result['configs'], 1):
            report_lines.append("    Config {}: {}".format(i, cfg))
        report_lines.append("  Outputs per config: {}".format(result['outputs_per_config']))
        report_lines.append("  Calculation: {} configs x {} outputs/config = {} columns".format(
            result['num_configs'], result['outputs_per_config'], result['total_columns']))
        report_lines.append("  Output columns: {}".format(
            ', '.join(result['outputs']) if result['outputs'] else 'N/A'))

    elif result['type'] == 'static':
        report_lines.append("{}:".format(factor_name))
        report_lines.append("  Type: Static factor (no parameters)")
        report_lines.append("  Calculation: 1 column")
        report_lines.append("  Output columns: {}".format(
            ', '.join(result['outputs']) if result['outputs'] else 'N/A'))

    report_lines.append("")

report_lines.append("=" * 90)
report_lines.append("COLUMN COUNT SUMMARY")
report_lines.append("=" * 90)
report_lines.append("")

# Detailed factor summary table
report_lines.append("{:<15} {:<12} {:<15} {:<12}".format(
    "Factor", "Type", "Count", "Total Cols"))
report_lines.append("-" * 90)

for factor_name in sorted(results.keys()):
    result = results[factor_name]
    if result['type'] == 'periods':
        count_str = "{}x{}".format(result['num_periods'], result['outputs_per_period'])
    elif result['type'] == 'configs':
        count_str = "{}x{}".format(result['num_configs'], result['outputs_per_config'])
    else:
        count_str = "static"

    report_lines.append("{:<15} {:<12} {:<15} {:<12}".format(
        factor_name, result['type'], count_str, result['total_columns']))

report_lines.append("-" * 90)
report_lines.append("{:<15} {:<12} {:<15} {:<12}".format(
    "TOTAL", "", "", total_columns))
report_lines.append("")

report_lines.append("=" * 90)
report_lines.append("AUDIT FINDINGS")
report_lines.append("=" * 90)
report_lines.append("")
report_lines.append("Metadata Claims:       {} columns".format(config['metadata']['total_factors']['layer1']))
report_lines.append("Actual Calculation:    {} columns".format(total_columns))
report_lines.append("Difference:            {} columns {}".format(
    abs(config['metadata']['total_factors']['layer1'] - total_columns),
    "MISSING" if total_columns < config['metadata']['total_factors']['layer1'] else "EXCESS"))
report_lines.append("")

report_lines.append("ISSUE ANALYSIS:")
report_lines.append("-" * 90)
report_lines.append("The Layer1 configuration declares {} total output columns in metadata.".format(
    config['metadata']['total_factors']['layer1']))
report_lines.append("However, the actual factor configuration only generates {} columns.".format(total_columns))
report_lines.append("This represents a {} column shortfall.".format(
    abs(config['metadata']['total_factors']['layer1'] - total_columns)))
report_lines.append("")

report_lines.append("BREAKDOWN BY FACTOR TYPE:")
report_lines.append("-" * 90)

new_factors = ['SAR', 'AROON', 'ADOSC', 'KDJ']
existing_factors = [f for f in sorted(results.keys()) if f not in new_factors]

report_lines.append("")
report_lines.append("Existing Factors (pre-existing):")
sum_existing = 0
for factor_name in existing_factors:
    cols = results[factor_name]['total_columns']
    sum_existing += cols
    report_lines.append("  {:<15} {:>3} columns".format(factor_name, cols))
report_lines.append("  {:<15} {:>3} columns".format("SUBTOTAL", sum_existing))
report_lines.append("")

report_lines.append("New Factors (recently added - SAR/AROON/ADOSC/KDJ):")
sum_new = 0
for factor_name in new_factors:
    if factor_name in results:
        cols = results[factor_name]['total_columns']
        sum_new += cols
        report_lines.append("  {:<15} {:>3} columns".format(factor_name, cols))
report_lines.append("  {:<15} {:>3} columns".format("SUBTOTAL", sum_new))
report_lines.append("")

report_lines.append("Total from all factors: {} columns".format(sum_existing + sum_new))
report_lines.append("")

report_lines.append("=" * 90)
report_lines.append("NEW FACTORS VERIFICATION")
report_lines.append("=" * 90)
report_lines.append("")

for factor_name in new_factors:
    if factor_name in results:
        result = results[factor_name]
        report_lines.append("[OK] {}: {} columns generated".format(factor_name, result['total_columns']))
    else:
        report_lines.append("[MISSING] {}: NOT FOUND in configuration!".format(factor_name))

report_lines.append("")

report_lines.append("=" * 90)
report_lines.append("RECOMMENDATIONS")
report_lines.append("=" * 90)
report_lines.append("")

if total_columns < config['metadata']['total_factors']['layer1']:
    missing = config['metadata']['total_factors']['layer1'] - total_columns
    report_lines.append("ACTION REQUIRED: The configuration is missing {} columns.".format(missing))
    report_lines.append("")
    report_lines.append("Gap Analysis: 55 actual vs 85 claimed = 30 columns missing")
    report_lines.append("")
    report_lines.append("Possible solutions:")
    report_lines.append("  1. Expand existing factor period/config counts")
    report_lines.append("  2. Add new indicator configurations")
    report_lines.append("  3. Add derived indicator variations")
    report_lines.append("  4. OR correct metadata to actual value (55)")
    report_lines.append("")
    report_lines.append("To reach 85 columns from current 55, you need +30 more columns:")
    report_lines.append("  Option A: Expand RSI from 5 periods to 15 periods")
    report_lines.append("           5 extra periods x 3 outputs = 15 columns (total RSI: 30)")
    report_lines.append("           Still need: 15 more columns")
    report_lines.append("")
    report_lines.append("  Option B: Add more EMA/SMA periods")
    report_lines.append("           EMA: 5 + 10 periods = 10 columns (instead of 5)")
    report_lines.append("           SMA: 5 + 10 periods = 10 columns (instead of 5)")
    report_lines.append("           Subtotal: +10 columns")
    report_lines.append("           Still need: 20 more columns")
    report_lines.append("")
    report_lines.append("  Option C: Add multiple MACD configurations")
    report_lines.append("           Current MACD: 1 config x 3 = 3 columns")
    report_lines.append("           Extended MACD: 10 configs x 3 = 30 columns (+27)")
    report_lines.append("           This would overshoot to 82 columns")
    report_lines.append("")
    report_lines.append("  Recommended: Balanced approach")
    report_lines.append("    - Keep SAR/AROON/ADOSC/KDJ as is (7 columns)")
    report_lines.append("    - Add more volatility indicators (Keltner Channels, etc)")
    report_lines.append("    - Expand existing multi-period factors")
    report_lines.append("    - Update metadata once configuration is finalized")
else:
    report_lines.append("Configuration status: OK - {} columns match metadata claim".format(total_columns))

report_lines.append("")
report_lines.append("=" * 90)

# Write report
with open('AGENT1_LAYER1_AUDIT.txt', 'w', encoding='utf-8') as f:
    f.write('\n'.join(report_lines))

# Also print to console
print('\n'.join(report_lines))

print("\n\n[AUDIT COMPLETE]")
print("Report written to: AGENT1_LAYER1_AUDIT.txt")
