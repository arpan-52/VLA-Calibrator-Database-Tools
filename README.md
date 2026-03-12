# VLA Calibrator Database Tools

Simple Python scripts to convert NRAO's web-based VLA calibrator list into JSON format for easier programmatic access.

---

## Background

The NRAO's VLA calibrator database is available as web tables, which are not ideal for automated workflows. These tools scrape the data and convert it into structured JSON, making it easier to integrate into pipelines and search programs.

---

## What It Does

* **Web scraping**: Downloads calibrator data from the NRAO website
* **JSON conversion**: Converts web tables into structured JSON
* **Query tool**: CLI interface to search the JSON database
* **Pipeline friendly**: JSON format is widely supported and easy to parse

---

## Files

* `scraper.py` – Downloads and converts calibrator data to JSON
* `query.py` – CLI tool to query the JSON database
* `vla_calibrators.json` – The generated JSON file

---

## Installation

Install required Python packages:

```bash
pip install requests beautifulsoup4 lxml
```

## Usage

### Generate the JSON database from web

```bash
python scraper.py
```

This downloads the calibrator list from NRAO and saves it as `vla_calibrators.json`.

### Generate from local HTML file

```bash
python scraper.py callist.html output.json
```

### Query the JSON database

```bash
python query.py vla_calibrators.json
```

Interactive menu to look up calibrators by name, frequency band, or configuration.

---

## Data Structure

Each calibrator entry contains:

**Positional Information**
- J2000 coordinates (RA, DEC, position codes)
- B1950 coordinates (when available)
- Position references and alternative names

**Observational Data**
- Frequency bands with measured flux densities
- VLA configuration suitability (A, B, C, D arrays)
- UV coverage ranges in kilolambda (kλ)

---

## JSON Schema

```json
{
  "calibrators": [
    {
      "header": {
        "j2000": {
          "iau_name": "0137+331",
          "equinox": "J2000",
          "pc": "B",
          "ra": "01h37m41.299431s",
          "dec": "33d09'35.132990''",
          "pos_ref": "Aug01",
          "alt_name": "3C48"
        },
        "b1950": {
          "iau_name": "0134+329",
          "equinox": "B1950",
          "pc": "B",
          "ra": "01h34m49.826400s",
          "dec": "32d54'20.259000''"
        }
      },
      "bands": [
        {
          "band": "20cm",
          "band_code": "L",
          "a_code": "X",
          "b_code": "P",
          "c_code": "P",
          "d_code": "P",
          "flux_jy": 16.5,
          "uvmin_klambda": null,
          "uvmax_klambda": 40.0
        }
      ]
    }
  ]
}
```

---

## Example Output

```
Calibrator: 0137+331 (J2000)
  RA: 01h37m41.299431s
  DEC: 33d09'35.132990''
  Position Code: B
  Position Reference: Aug01
  Alt Name: 3C48
B1950 Name: 0134+329
  RA: 01h34m49.826400s
  DEC: 32d54'20.259000''
Bands:
  90cm [P]: A=S B=S C=S D=S Flux=42.00 Jy UVMIN= UVMAX=
  20cm [L]: A=X B=P C=P D=P Flux=16.50 Jy UVMIN= UVMAX=40.0
  6cm [C]: A=X B=S C=P D=P Flux=5.48 Jy UVMIN= UVMAX=40.0
```

---

## Configuration Codes

| Code | Meaning   | Usage                         |
|------|-----------|-------------------------------|
| P    | Primary   | Recommended calibrator        |
| S    | Secondary | Acceptable alternative        |
| W    | Weak      | Phase calibration only        |
| X    | Excluded  | Avoid for this config         |
| ?    | Unknown   | Not yet observed              |

### Array Configurations

| Array | Baseline | Resolution (@20cm) |
|-------|----------|-------------------|
| A     | 36 km    | ~0.04″            |
| B     | 11 km    | ~0.13″            |
| C     | 3.4 km   | ~0.4″             |
| D     | 1 km     | ~1.3″             |

---

## Typical Python Workflow

```python
import json

# Load the calibrator database
with open('vla_calibrators.json', 'r') as f:
    data = json.load(f)

# Find 20cm calibrators suitable for C-array
for calib in data['calibrators']:
    for band in calib['bands']:
        if band['band'] == '20cm' and band['c_code'] == 'P':
            name = calib['header']['j2000']['iau_name']
            flux = band['flux_jy']
            print(f"{name}: {flux} Jy")
```

### Find calibrators by flux threshold

```python
import json

with open('vla_calibrators.json', 'r') as f:
    data = json.load(f)

# Find all calibrators with flux > 5 Jy at 6cm
strong_calibrators = []
for calib in data['calibrators']:
    for band in calib['bands']:
        if band['band'] == '6cm' and band['flux_jy'] and band['flux_jy'] > 5.0:
            strong_calibrators.append({
                'name': calib['header']['j2000']['iau_name'],
                'flux': band['flux_jy'],
                'a_code': band['a_code']
            })

# Sort by flux
strong_calibrators.sort(key=lambda x: x['flux'], reverse=True)
for cal in strong_calibrators[:10]:
    print(f"{cal['name']}: {cal['flux']:.2f} Jy (A-config: {cal['a_code']})")
```

### Integration with pandas

```python
import json
import pandas as pd

with open('vla_calibrators.json', 'r') as f:
    data = json.load(f)

# Flatten to DataFrame for analysis
rows = []
for calib in data['calibrators']:
    j2000 = calib['header']['j2000']
    for band in calib['bands']:
        rows.append({
            'name': j2000['iau_name'],
            'ra': j2000['ra'],
            'dec': j2000['dec'],
            'alt_name': j2000.get('alt_name', ''),
            **band
        })

df = pd.DataFrame(rows)

# Find best Q-band calibrators for A-array
q_band = df[(df['band'] == '0.7cm') & (df['a_code'] == 'P')]
print(q_band[['name', 'flux_jy', 'alt_name']].head(10))
```

---

## Acknowledgments

Feel free to use it in your projects and pipelines. If it makes your life slightly easier, acknowledge this GitHub repository.

---

## License

MIT License - Use freely with attribution.
