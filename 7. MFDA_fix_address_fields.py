import pandas as pd
import re

def is_street_address(address_str):
    """Check if string looks like a street address"""
    if not address_str or pd.isna(address_str):
        return False
    
    address = str(address_str).strip()
    if not address or address.lower() in ['nan', 'null', 'none', '']:
        return False
    
    # Street indicators
    street_patterns = [
        r'\b(street|st|avenue|ave|road|rd|drive|dr|boulevard|blvd|lane|ln)\b',
        r'\b(rue|autoroute|boul|route|rte|chemin|ch)\b',
        r'\b(place|pl|court|ct|crescent|cres|way|circle|cir)\b',
        r'\d+.*?(street|st|avenue|ave|road|rd|drive|dr|boulevard|blvd)',
        r'\d+.*?(rue|autoroute|boul|route|rte)'
    ]
    
    for pattern in street_patterns:
        if re.search(pattern, address, re.IGNORECASE):
            return True
    
    return False

def is_suite_info(address_str):
    """Check if string looks like suite/unit information"""
    if not address_str or pd.isna(address_str):
        return False
    
    address = str(address_str).strip()
    if not address or address.lower() in ['nan', 'null', 'none', '']:
        return False
    
    # Suite patterns
    suite_patterns = [
        r'^(suite|ste|bureau|unit|apt|apartment)\s*[#]?\s*\d+[a-z]?$',
        r'^#\d+[a-z]?$',
        r'^(floor|level|étage)\s+\d+$',
    ]
    
    for pattern in suite_patterns:
        if re.search(pattern, address, re.IGNORECASE):
            return True
    
    return len(address) < 15 and any(word in address.lower() for word in ['suite', 'unit', 'bureau', 'apt', '#'])

def fix_address_fields():
    """Fix address field mismatches"""
    
    print("Reading MFDA_advisors_contactdb_cad_final.csv...")
    df = pd.read_csv('MFDA_advisors_contactdb_cad_final.csv')
    
    print(f"Total records: {len(df)}")
    
    fixes_made = 0
    fix_log = []
    
    for index, row in df.iterrows():
        addr1 = row['Address1']
        addr2 = row['Address2']
        
        addr1_str = str(addr1).strip() if pd.notna(addr1) else ""
        addr2_str = str(addr2).strip() if pd.notna(addr2) else ""
        
        # Case 1: Address2 has street address data but Address1 is empty/null
        if ((not addr1_str or addr1_str.lower() in ['nan', 'null', 'none', '']) and 
            addr2_str and addr2_str.lower() not in ['nan', 'null', 'none', '']):
            
            if is_street_address(addr2_str):
                # Move Address2 to Address1
                df.at[index, 'Address1'] = addr2_str
                df.at[index, 'Address2'] = ""
                
                fix_log.append({
                    'row': index,
                    'name': f"{row['FirstName']} {row['LastName']}",
                    'action': 'Moved Address2 to Address1',
                    'old_addr1': addr1_str,
                    'old_addr2': addr2_str,
                    'new_addr1': addr2_str,
                    'new_addr2': ""
                })
                fixes_made += 1
                
        # Case 2: Address1 has only suite info and Address2 is empty
        elif (addr1_str and is_suite_info(addr1_str) and 
              (not addr2_str or addr2_str.lower() in ['nan', 'null', 'none', ''])):
            
            # Move suite info from Address1 to Address2, clear Address1
            df.at[index, 'Address1'] = ""
            df.at[index, 'Address2'] = addr1_str
            
            fix_log.append({
                'row': index,
                'name': f"{row['FirstName']} {row['LastName']}",
                'action': 'Moved suite info to Address2',
                'old_addr1': addr1_str,
                'old_addr2': addr2_str,
                'new_addr1': "",
                'new_addr2': addr1_str
            })
            fixes_made += 1
            
        # Case 3: Address1 has street address + suite, Address2 is empty
        elif (addr1_str and 
              any(suite_word in addr1_str.lower() for suite_word in ['suite', 'unit', 'bureau', 'apt', '#']) and
              is_street_address(addr1_str) and
              (not addr2_str or addr2_str.lower() in ['nan', 'null', 'none', ''])):
            
            # Try to separate street address from suite info
            suite_match = re.search(r'(.*?)\s*[,]?\s*((suite|ste|unit|bureau|apt|apartment)\s*[#]?\s*\d+[a-z]?|#\d+[a-z]?)(\s|$)', addr1_str, re.IGNORECASE)
            
            if suite_match:
                street_part = suite_match.group(1).strip()
                suite_part = suite_match.group(2).strip()
                
                if street_part and is_street_address(street_part):
                    df.at[index, 'Address1'] = street_part
                    df.at[index, 'Address2'] = suite_part
                    
                    fix_log.append({
                        'row': index,
                        'name': f"{row['FirstName']} {row['LastName']}",
                        'action': 'Split street and suite',
                        'old_addr1': addr1_str,
                        'old_addr2': addr2_str,
                        'new_addr1': street_part,
                        'new_addr2': suite_part
                    })
                    fixes_made += 1
    
    # Clean up any remaining 'nan' strings
    df['Address1'] = df['Address1'].replace(['nan', 'NaN', 'null', 'NULL', 'None'], '')
    df['Address2'] = df['Address2'].replace(['nan', 'NaN', 'null', 'NULL', 'None'], '')
    
    # Save the corrected file
    output_filename = 'MFDA_advisors_contactdb_cad_corrected.csv'
    df.to_csv(output_filename, index=False)
    
    # Save the fix log
    if fix_log:
        fix_df = pd.DataFrame(fix_log)
        fix_df.to_csv('address_field_fixes_log.csv', index=False)
        
        print(f"\nFixes applied: {fixes_made}")
        print(f"Fix log saved to: address_field_fixes_log.csv")
        
        print("\nSample fixes made:")
        for i, fix in enumerate(fix_log[:5]):
            print(f"Row {fix['row']} - {fix['name']}:")
            print(f"  Action: {fix['action']}")
            print(f"  Old Address1: '{fix['old_addr1']}'")
            print(f"  Old Address2: '{fix['old_addr2']}'")
            print(f"  New Address1: '{fix['new_addr1']}'")
            print(f"  New Address2: '{fix['new_addr2']}'")
            print()
    else:
        print("No address field fixes needed!")
    
    # Final verification
    print("\n=== FINAL VERIFICATION ===")
    empty_addr1_with_addr2 = len(df[(df['Address1'] == '') & (df['Address2'] != '')])
    print(f"Rows with Address2 but no Address1: {empty_addr1_with_addr2}")
    
    total_with_addr1 = len(df[df['Address1'] != ''])
    print(f"Total records with Address1: {total_with_addr1}")
    print(f"Address1 success rate: {total_with_addr1/len(df)*100:.2f}%")
    
    print(f"\nOutput saved to: {output_filename}")
    
    return df

if __name__ == "__main__":
    try:
        result_df = fix_address_fields()
        print("\nAddress field correction completed successfully!")
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        import traceback
        traceback.print_exc() 