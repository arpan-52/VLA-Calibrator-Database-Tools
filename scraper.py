import requests
from bs4 import BeautifulSoup
import re
import json

def clean_line(s):
    """Clean markdown links, parentheses, stray URLs from a str line."""
    s = re.sub(r"\[([^\]]*)\]\([^\)]*\)", r"\1", s)
    s = re.sub(r"\([^\s)]+://[^\s)]+\)", '', s)  # Remove URLs in ()
    s = re.sub(r"http[s]?://\S+", "", s)
    return s.strip()

def parse_float_safe(val):
    """Safely parse a string to float, return None if invalid."""
    if not val or not val.strip():
        return None
    try:
        return float(val.strip())
    except ValueError:
        return None

def parse_band_line_robust(line):
    """
    Robust parser for VLA band lines using position-based UV parsing.
    
    Uses actual column positions from header to correctly assign UVMIN/UVMAX values.
    UVMIN starts at position 35, UVMAX starts at position 46.
    """
    # Remove any trailing comments like "visplot"
    original_line = line
    line_clean = re.sub(r'\s+visplot\s*$', '', line).strip()
    
    print(f"    Parsing band line: '{line_clean}'")
    
    try:
        # Split the line into parts for basic parsing
        parts = line_clean.split()
        if len(parts) < 7:
            print(f"    Not enough parts: {len(parts)}")
            return None
            
        print(f"    Split parts: {parts}")
        
        # Extract basic fields using split method
        band = parts[0]
        
        # Find flux position
        flux_idx = -1
        for i, part in enumerate(parts):
            if re.match(r'^\d*\.?\d+$', part) and float(part) > 0.05:
                flux_idx = i
                break
        
        if flux_idx == -1:
            print(f"    Could not find flux value")
            return None
            
        flux = parts[flux_idx]
        
        # Extract codes (everything between band and flux)
        codes = parts[1:flux_idx]
        if len(codes) < 5:
            print(f"    Not enough codes: {len(codes)}")
            return None
            
        band_code = codes[0]
        a_code = codes[1]
        b_code = codes[2] 
        c_code = codes[3]
        d_code = codes[4]
        
        print(f"    Band: {band}, Code: {band_code}, Antenna codes: [{a_code},{b_code},{c_code},{d_code}], Flux: {flux}")
        
        # Position-based UV parsing using header-derived column positions
        uvmin_col_pos = 35  # UVMIN column starts at position 35
        uvmax_col_pos = 46  # UVMAX column starts at position 46
        
        uvmin = ""
        uvmax = ""
        
        # Find all numeric values after the flux in the original line
        uv_candidates = []
        for i in range(flux_idx + 1, len(parts)):
            if re.match(r'^\d*\.?\d+$', parts[i]):
                # Find the position of this number in the original line
                search_start = original_line.find(flux) + len(flux)
                pos = original_line.find(parts[i], search_start)
                uv_candidates.append((parts[i], pos))
                print(f"      UV candidate: '{parts[i]}' at position {pos}")
        
        # Assign UV values based on column positions
        # Check UVMAX first since it comes after UVMIN
        for uv_value, pos in uv_candidates:
            if pos >= uvmax_col_pos:  # Check UVMAX first
                if not uvmax:
                    uvmax = uv_value
                    print(f"      Assigned UVMAX: '{uv_value}' (pos {pos} >= {uvmax_col_pos})")
            elif pos >= uvmin_col_pos:  # Then check UVMIN
                if not uvmin:
                    uvmin = uv_value  
                    print(f"      Assigned UVMIN: '{uv_value}' (pos {pos} >= {uvmin_col_pos})")
            else:
                print(f"      UV value '{uv_value}' at pos {pos} is before columns - ignoring")
        
        # Fallback logic
        if not uvmin and not uvmax and uv_candidates:
            # Single value - assign to UVMAX based on analysis
            uvmax = uv_candidates[0][0]
            print(f"      FALLBACK: Single UV '{uvmax}' assigned to UVMAX")
        
        result = {
            "band": band,
            "band_code": band_code,
            "a_code": a_code,
            "b_code": b_code,
            "c_code": c_code,
            "d_code": d_code,
            "flux_jy": parse_float_safe(flux),
            "uvmin_klambda": parse_float_safe(uvmin),
            "uvmax_klambda": parse_float_safe(uvmax),
        }
        
        print(f"    Final result: UVMIN='{uvmin}', UVMAX='{uvmax}'")
        return result
        
    except Exception as e:
        print(f"Error parsing band line '{original_line}': {e}")
        return None

def parse_cal_block(block_lines):
    """Parse a calibrator block and return a dictionary."""
    bands = []
    header = {}
    b1950 = {}
    
    # Regex patterns for header parsing
    jheader_pat = re.compile(
        r"^(?:\[(?P<iauname>\S+)\]\([^\)]+\)|(?P<iauname2>\S+))\s+J2000\s+(?P<pc>\w)\s+(?P<ra>\S+)\s+(?P<dec>\S+)\s*(?P<posref>[A-Za-z0-9]+)?\s*(?P<altname>[A-Za-z0-9.]+)?"
    )
    bheader_pat = re.compile(
        r"^(?:\[(?P<iauname>\S+)\]|(?P<iauname2>\S+))\s+B1950\s+(?P<pc>\w)\s+(?P<ra>\S+)\s+(?P<dec>\S+)"
    )
    
    # Pattern to identify band lines - look for band format at start of line
    band_line_pat = re.compile(r'^\s*([0-9.]+(?:cm|mm))\s+([A-Z])\s+')

    lines = [clean_line(l) for l in block_lines if l.strip() and 
             not l.strip().startswith('-') and 
             not l.strip().startswith('=') and 
             not l.strip().startswith('BAND')]

    print(f"Processing calibrator block with {len(lines)} lines")
    
    for i, s in enumerate(lines):
        print(f"  Line {i}: '{s}'")
        
        # Try J2000 header
        m = jheader_pat.match(s)
        if m:
            iau = m.group('iauname') or m.group('iauname2')
            header = {
                "iau_name": iau or "",
                "equinox": "J2000",
                "pc": m.group('pc') or "",
                "ra": m.group('ra') or "",
                "dec": m.group('dec') or "",
                "pos_ref": m.group('posref') or "",
                "alt_name": m.group('altname') or "",
            }
            print(f"    Found J2000 header: {iau}")
            continue
            
        # Try B1950 header
        m = bheader_pat.match(s)
        if m:
            iau = m.group('iauname') or m.group('iauname2')
            b1950 = {
                "iau_name": iau or "",
                "equinox": "B1950",
                "pc": m.group('pc') or "",
                "ra": m.group('ra') or "",
                "dec": m.group('dec') or "",
            }
            print(f"    Found B1950 header: {iau}")
            continue
            
        # Try band data - use robust parsing
        if band_line_pat.match(s):
            band_data = parse_band_line_robust(s)
                
            if band_data:
                bands.append(band_data)
                print(f"    Added band: {band_data['band']} code={band_data['band_code']} with antenna codes [{band_data['a_code']},{band_data['b_code']},{band_data['c_code']},{band_data['d_code']}], UVMIN={band_data['uvmin_klambda']}, UVMAX={band_data['uvmax_klambda']}")

    # Create calibrator dictionary
    calibrator = {
        "header": {
            "j2000": header if header else {
                "iau_name": "",
                "equinox": "J2000",
                "pc": "",
                "ra": "",
                "dec": "",
                "pos_ref": "",
                "alt_name": ""
            },
            "b1950": b1950 if b1950 else {
                "iau_name": "",
                "equinox": "B1950",
                "pc": "",
                "ra": "",
                "dec": ""
            }
        },
        "bands": bands
    }
    
    print(f"Created calibrator: {header.get('iau_name', 'Unknown')} with {len(bands)} bands")
    return calibrator

def scrape_and_export_json(url, json_file="vla_calibrators.json"):
    """Scrape VLA calibrator list and export to JSON."""
    print(f"Scraping VLA calibrator list from: {url}")
    resp = requests.get(url)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, 'html.parser')

    calibrators = []
    in_block = False
    block_lines = []
    calibrator_count = 0
    
    # Search every <pre> tag (calibrators are in preformatted blocks)
    for pre in soup.find_all('pre'):
        lines = pre.get_text().splitlines()
        for idx, line in enumerate(lines):
            # Every block starts with calibrator J2000 entry
            if "J2000" in line:
                in_block = True
                block_lines = [line]
                continue
            if in_block:
                block_lines.append(line)
                # Each block ends with a blank line or EOF
                if idx+1 == len(lines) or not lines[idx+1].strip():
                    print(f"\n=== Processing calibrator {calibrator_count + 1} ===")
                    try:
                        calibrator = parse_cal_block(block_lines)
                        calibrators.append(calibrator)
                        calibrator_count += 1
                    except Exception as e:
                        print(f"Error processing calibrator block: {e}")
                        print(f"Block lines were: {block_lines}")
                    in_block = False

    # Create final JSON structure
    data = {
        "calibrators": calibrators
    }
    
    # Write JSON with pretty formatting
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\nExtracted {len(calibrators)} calibrators. JSON saved as {json_file}")
    
    # Print a summary of the first few calibrators
    print("\n=== SUMMARY ===")
    for i, calib in enumerate(calibrators[:5]):
        name = calib["header"]["j2000"].get("iau_name", "Unknown")
        bands = calib.get("bands", [])
        print(f"{i+1}. {name}: {len(bands)} bands")
        for band in bands[:3]:  # Show first 3 bands
            band_name = band.get("band", "")
            a_code = band.get("a_code", "")
            b_code = band.get("b_code", "")
            c_code = band.get("c_code", "")
            d_code = band.get("d_code", "")
            uvmin = band.get("uvmin_klambda", "")
            uvmax = band.get("uvmax_klambda", "")
            print(f"   {band_name}: Codes=[{a_code},{b_code},{c_code},{d_code}] UVMIN={uvmin}, UVMAX={uvmax}")

def scrape_from_file(html_file, json_file="vla_calibrators.json"):
    """Scrape VLA calibrator list from local HTML file and export to JSON."""
    print(f"Reading VLA calibrator list from local file: {html_file}")
    
    with open(html_file, 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    soup = BeautifulSoup(html_content, 'html.parser')

    calibrators = []
    in_block = False
    block_lines = []
    calibrator_count = 0
    
    # Search every <pre> tag (calibrators are in preformatted blocks)
    for pre in soup.find_all('pre'):
        lines = pre.get_text().splitlines()
        for idx, line in enumerate(lines):
            # Every block starts with calibrator J2000 entry
            if "J2000" in line:
                in_block = True
                block_lines = [line]
                continue
            if in_block:
                block_lines.append(line)
                # Each block ends with a blank line or EOF
                if idx+1 == len(lines) or not lines[idx+1].strip():
                    print(f"\n=== Processing calibrator {calibrator_count + 1} ===")
                    try:
                        calibrator = parse_cal_block(block_lines)
                        calibrators.append(calibrator)
                        calibrator_count += 1
                    except Exception as e:
                        print(f"Error processing calibrator block: {e}")
                        print(f"Block lines were: {block_lines}")
                    in_block = False

    # Create final JSON structure
    data = {
        "calibrators": calibrators
    }
    
    # Write JSON with pretty formatting
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"\nExtracted {len(calibrators)} calibrators. JSON saved as {json_file}")
    
    # Print a summary
    print("\n=== SUMMARY ===")
    for i, calib in enumerate(calibrators[:5]):
        name = calib["header"]["j2000"].get("iau_name", "Unknown")
        bands = calib.get("bands", [])
        print(f"{i+1}. {name}: {len(bands)} bands")
        for band in bands[:3]:
            band_name = band.get("band", "")
            a_code = band.get("a_code", "")
            b_code = band.get("b_code", "")
            c_code = band.get("c_code", "")
            d_code = band.get("d_code", "")
            uvmin = band.get("uvmin_klambda", "")
            uvmax = band.get("uvmax_klambda", "")
            print(f"   {band_name}: Codes=[{a_code},{b_code},{c_code},{d_code}] UVMIN={uvmin}, UVMAX={uvmax}")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        # If argument provided, treat as local HTML file
        html_file = sys.argv[1]
        output_file = sys.argv[2] if len(sys.argv) > 2 else "vla_calibrators.json"
        scrape_from_file(html_file, output_file)
    else:
        # Default: scrape from web
        scrape_and_export_json("https://science.nrao.edu/facilities/vla/observing/callist")
