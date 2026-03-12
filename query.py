import json
import os
import sys

def load_json(json_file):
    """Load JSON file and return data."""
    if not os.path.exists(json_file):
        print(f"ERROR: JSON file '{json_file}' not found!")
        return None
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        print(f"ERROR: Failed to parse JSON file: {e}")
        return None

def find_calibrator_by_name(data, iau_name):
    """Find and return calibrator dict matching given J2000 IAU_NAME."""
    if data is None:
        return None
    
    calibrators = data.get("calibrators", [])
    for calib in calibrators:
        j2000 = calib.get("header", {}).get("j2000", {})
        name = j2000.get("iau_name", "").strip()
        if name == iau_name:
            return calib
    return None

def list_calibrators_by_band(data, band_name):
    """Return list of calibrators having the specified band."""
    if data is None:
        return []
    
    found = []
    calibrators = data.get("calibrators", [])
    for calib in calibrators:
        bands = calib.get("bands", [])
        for band in bands:
            if band.get("band", "").strip() == band_name:
                found.append(calib)
                break
    return found

def list_calibrators_by_config(data, band_name, config, code="P"):
    """
    Return list of calibrators suitable for a specific configuration.
    
    Args:
        data: The loaded JSON data
        band_name: Band to search (e.g., "20cm", "6cm")
        config: VLA configuration ("A", "B", "C", or "D")
        code: Suitability code to match (default "P" for Primary)
    
    Returns:
        List of calibrators matching the criteria
    """
    if data is None:
        return []
    
    config_key = f"{config.lower()}_code"
    found = []
    calibrators = data.get("calibrators", [])
    
    for calib in calibrators:
        bands = calib.get("bands", [])
        for band in bands:
            if band.get("band", "").strip() == band_name:
                if band.get(config_key, "").strip() == code:
                    found.append((calib, band))
                break
    return found

def print_calibrator(calib):
    """Print readable info about a calibrator dict."""
    if calib is None:
        print("No calibrator data to display.")
        return
    
    header = calib.get("header", {})
    j2000 = header.get("j2000", {})
    b1950 = header.get("b1950", {})
    
    if not j2000:
        print("ERROR: Missing J2000 data for calibrator")
        return
    
    print(f"Calibrator: {j2000.get('iau_name', 'N/A')} (J2000)")
    print(f"  RA: {j2000.get('ra', '')}")
    print(f"  DEC: {j2000.get('dec', '')}")
    print(f"  Position Code: {j2000.get('pc', '')}")
    print(f"  Position Reference: {j2000.get('pos_ref', '')}")
    print(f"  Alt Name: {j2000.get('alt_name', '')}")
    
    if b1950 and b1950.get("iau_name"):
        print(f"B1950 Name: {b1950.get('iau_name')}")
        print(f"  RA: {b1950.get('ra')}")
        print(f"  DEC: {b1950.get('dec')}")
    
    print("Bands:")
    bands = calib.get("bands", [])
    if not bands:
        print("  No band data available")
    else:
        for band in bands:
            band_name = band.get("band", "")
            band_code = band.get("band_code", "")
            a_code = band.get("a_code", "")
            b_code = band.get("b_code", "")
            c_code = band.get("c_code", "")
            d_code = band.get("d_code", "")
            flux = band.get("flux_jy", "")
            uvmin = band.get("uvmin_klambda", "")
            uvmax = band.get("uvmax_klambda", "")
            
            # Format flux nicely
            flux_str = f"{flux:.2f}" if isinstance(flux, (int, float)) else str(flux)
            uvmin_str = f"{uvmin}" if uvmin is not None else ""
            uvmax_str = f"{uvmax}" if uvmax is not None else ""
            
            print(f"  {band_name} [{band_code}]: "
                  f"A={a_code} B={b_code} C={c_code} D={d_code} "
                  f"Flux={flux_str} Jy "
                  f"UVMIN={uvmin_str} UVMAX={uvmax_str}")
    
    print("-" * 60)

def interactive_query(json_file):
    """Main interactive query function."""
    print(f"Loading JSON file: {json_file}")
    data = load_json(json_file)
    
    if data is None:
        print("Failed to load JSON file. Exiting.")
        return
    
    calibrators = data.get("calibrators", [])
    calibrator_count = len(calibrators)
    print(f"Loaded JSON with {calibrator_count} calibrators.")
    
    if calibrator_count == 0:
        print("No calibrators found in JSON file.")
        return
    
    while True:
        print("\nChoose an option:")
        print("1. Find calibrator by J2000 IAU_NAME")
        print("2. List calibrators with a specified band")
        print("3. Find calibrators by band and configuration")
        print("4. Show first 5 calibrators")
        print("5. Exit")
        
        try:
            choice = input("Enter choice (1-5): ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nExiting.")
            break
            
        if choice == '1':
            try:
                name = input("Enter exact J2000 IAU_NAME (e.g., 0005+383): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nOperation cancelled.")
                continue
                
            if not name:
                print("Please enter a valid calibrator name.")
                continue
                
            calib = find_calibrator_by_name(data, name)
            if calib:
                print_calibrator(calib)
            else:
                print(f"Calibrator '{name}' not found.")
                # Show some similar names
                similar = []
                for c in calibrators:
                    j2000 = c.get("header", {}).get("j2000", {})
                    cname = j2000.get("iau_name", "").strip()
                    if name.lower() in cname.lower() or cname.lower() in name.lower():
                        similar.append(cname)
                
                if similar:
                    print(f"Similar names found: {', '.join(similar[:5])}")
                    
        elif choice == '2':
            try:
                band = input("Enter band name (e.g., 20cm, 6cm): ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nOperation cancelled.")
                continue
                
            if not band:
                print("Please enter a valid band name.")
                continue
                
            calib_list = list_calibrators_by_band(data, band)
            print(f"Found {len(calib_list)} calibrators with band '{band}'. Showing first 10:")
            
            for i, cal in enumerate(calib_list[:10]):
                j2000 = cal.get("header", {}).get("j2000", {})
                jname = j2000.get("iau_name", "Unknown")
                print(f"  {i+1}. {jname}")
                
        elif choice == '3':
            try:
                band = input("Enter band name (e.g., 20cm, 6cm): ").strip()
                config = input("Enter configuration (A, B, C, or D): ").strip().upper()
                code = input("Enter suitability code (P=Primary, S=Secondary) [default: P]: ").strip().upper()
                if not code:
                    code = "P"
            except (EOFError, KeyboardInterrupt):
                print("\nOperation cancelled.")
                continue
            
            if not band or config not in ['A', 'B', 'C', 'D']:
                print("Please enter valid band and configuration.")
                continue
            
            results = list_calibrators_by_config(data, band, config, code)
            print(f"Found {len(results)} calibrators with band '{band}' suitable for {config}-config ({code}). Showing first 10:")
            
            for i, (cal, band_info) in enumerate(results[:10]):
                j2000 = cal.get("header", {}).get("j2000", {})
                jname = j2000.get("iau_name", "Unknown")
                flux = band_info.get("flux_jy", "?")
                flux_str = f"{flux:.2f}" if isinstance(flux, (int, float)) else str(flux)
                print(f"  {i+1}. {jname} - Flux: {flux_str} Jy")
                    
        elif choice == '4':
            print("First 5 calibrators in the database:")
            for i, cal in enumerate(calibrators[:5]):
                j2000 = cal.get("header", {}).get("j2000", {})
                jname = j2000.get("iau_name", "Unknown")
                bands = len(cal.get("bands", []))
                print(f"  {i+1}. {jname} ({bands} bands)")
                    
        elif choice == '5':
            print("Exiting.")
            break
            
        else:
            print("Invalid choice. Please enter 1, 2, 3, 4, or 5.")

def main():
    """Main function with command line argument support."""
    if len(sys.argv) > 1:
        json_file = sys.argv[1]
    else:
        # Try common JSON file names
        possible_files = [
            "vla_calibrators.json",
            "calibrators.json"
        ]
        
        json_file = None
        for filename in possible_files:
            if os.path.exists(filename):
                json_file = filename
                break
        
        if json_file is None:
            print("No JSON file found. Please specify one:")
            print("Usage: python query.py <json_file>")
            print(f"Looked for: {', '.join(possible_files)}")
            return
    
    interactive_query(json_file)

if __name__ == "__main__":
    main()
