import pandas as pd
import numpy as np

# Read the final CSV
df = pd.read_csv('MFDA_advisors_contactdb_cad_final.csv')

print("=== ANALYZING ADDRESS FIELD MISMATCHES ===")
print(f"Total records: {len(df)}")

# Check for various empty/null patterns in Address1
def is_empty_address1(addr):
    if pd.isna(addr):
        return True
    if str(addr).strip().lower() in ['', 'nan', 'null', 'none']:
        return True
    if str(addr).strip() == '':
        return True
    return False

def is_valid_address2(addr):
    if pd.isna(addr):
        return False
    if str(addr).strip().lower() in ['', 'nan', 'null', 'none']:
        return False
    if str(addr).strip() == '':
        return False
    return True

# Find problematic rows
problematic_rows = []
for index, row in df.iterrows():
    addr1 = row['Address1']
    addr2 = row['Address2']
    
    if is_empty_address1(addr1) and is_valid_address2(addr2):
        problematic_rows.append({
            'index': index,
            'Address1': str(addr1),
            'Address2': str(addr2),
            'City': row['City'],
            'FirstName': row['FirstName'],
            'LastName': row['LastName']
        })

print(f"\nRows with Address2 but empty/null Address1: {len(problematic_rows)}")

if problematic_rows:
    print("\nProblematic rows:")
    for i, row in enumerate(problematic_rows[:15]):  # Show first 15
        print(f"Row {row['index']}: '{row['FirstName']} {row['LastName']}'")
        print(f"  Address1: '{row['Address1']}'")
        print(f"  Address2: '{row['Address2']}'")
        print(f"  City: '{row['City']}'")
        print()

    # Check if Address2 contains actual street addresses that should be in Address1
    print("=== ANALYZING ADDRESS2 CONTENT ===")
    street_indicators = ['street', 'st', 'avenue', 'ave', 'road', 'rd', 'drive', 'dr', 
                        'boulevard', 'blvd', 'lane', 'ln', 'rue', 'autoroute', 'boul']
    
    should_be_address1 = []
    for row in problematic_rows:
        addr2_lower = row['Address2'].lower()
        if any(indicator in addr2_lower for indicator in street_indicators):
            should_be_address1.append(row)
    
    print(f"\nAddress2 entries that look like street addresses: {len(should_be_address1)}")
    for row in should_be_address1[:10]:  # Show first 10
        print(f"Row {row['index']}: Address2='{row['Address2']}' (should be Address1)")

# Also check for the reverse case: Address1 that looks like suite info
print("\n=== CHECKING FOR SUITE INFO IN ADDRESS1 ===")
suite_in_addr1 = []
for index, row in df.iterrows():
    addr1 = str(row['Address1']).strip()
    addr2 = str(row['Address2']).strip()
    
    # Check if Address1 looks like suite info and Address2 is empty
    if (addr1 and 
        any(word in addr1.lower() for word in ['suite', 'unit', 'bureau', 'apt', '#']) and
        len(addr1) < 20 and  # Short enough to be just suite info
        (is_empty_address1(addr2) or not is_valid_address2(addr2))):
        
        suite_in_addr1.append({
            'index': index,
            'Address1': addr1,
            'Address2': addr2,
            'City': row['City']
        })

print(f"Address1 entries that look like suite info only: {len(suite_in_addr1)}")
for row in suite_in_addr1[:5]:
    print(f"Row {row['index']}: Address1='{row['Address1']}' (looks like suite only)")

print(f"\nTotal address field issues to fix: {len(problematic_rows) + len(suite_in_addr1)}") 