#!/usr/bin/env python3
"""
Quick fix for MFDA_advisors_contactdb_cad_corrected.csv
Fixes rows where Address2 has data but Address1 is empty by moving Address2 to Address1.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def fix_address_fields():
    """Fix Address1/Address2 field issues in the corrected CSV"""
    try:
        # Read the corrected file
        input_file = 'MFDA_advisors_contactdb_cad_corrected.csv'
        logging.info(f"Reading {input_file}...")
        df = pd.read_csv(input_file)
        logging.info(f"Loaded {len(df)} records")
        
        # Find problematic rows
        problematic_mask = (
            (df['Address1'].isna() | (df['Address1'] == '')) & 
            (df['Address2'].notna() & (df['Address2'] != ''))
        )
        
        problematic_rows = df[problematic_mask]
        logging.info(f"Found {len(problematic_rows)} rows with empty Address1 but non-empty Address2")
        
        if len(problematic_rows) == 0:
            logging.info("No address field issues found!")
            return df
        
        # Show sample problematic rows
        logging.info("\nSample problematic rows before fix:")
        sample_rows = problematic_rows[['FirstName', 'LastName', 'Address1', 'Address2', 'City']].head(5)
        for idx, row in sample_rows.iterrows():
            logging.info(f"Row {idx}: {row['FirstName']} {row['LastName']} - Address1: '{row['Address1']}', Address2: '{row['Address2']}', City: {row['City']}")
        
        # Fix the issues
        fixes_made = 0
        for idx in df.index:
            address1 = df.loc[idx, 'Address1']
            address2 = df.loc[idx, 'Address2']
            
            # If Address1 is empty but Address2 has data, move Address2 to Address1
            if (pd.isna(address1) or address1 == '') and (pd.notna(address2) and address2 != ''):
                df.loc[idx, 'Address1'] = address2
                df.loc[idx, 'Address2'] = ''
                fixes_made += 1
                
                if fixes_made <= 10:  # Log first 10 fixes
                    logging.info(f"Fixed row {idx}: Moved '{address2}' from Address2 to Address1 for {df.loc[idx, 'FirstName']} {df.loc[idx, 'LastName']}")
        
        logging.info(f"Made {fixes_made} Address1/Address2 fixes")
        
        # Verify fixes
        remaining_issues = df[
            (df['Address1'].isna() | (df['Address1'] == '')) & 
            (df['Address2'].notna() & (df['Address2'] != ''))
        ]
        
        if len(remaining_issues) == 0:
            logging.info("✅ All address field issues have been resolved!")
        else:
            logging.warning(f"⚠️  Still found {len(remaining_issues)} rows with Address2 but no Address1")
        
        # Save the fixed file
        output_file = 'MFDA_advisors_contactdb_cad_corrected_fixed.csv'
        df.to_csv(output_file, index=False)
        logging.info(f"Saved fixed data to {output_file}")
        
        # Create a summary report
        logging.info("\n=== FIX SUMMARY ===")
        logging.info(f"Original records: {len(df)}")
        logging.info(f"Issues found: {len(problematic_rows)}")
        logging.info(f"Fixes applied: {fixes_made}")
        logging.info(f"Remaining issues: {len(remaining_issues)}")
        logging.info(f"Records with Address1: {len(df[df['Address1'].notna() & (df['Address1'] != '')])}")
        logging.info(f"Records with Address2: {len(df[df['Address2'].notna() & (df['Address2'] != '')])}")
        
        return df
        
    except Exception as e:
        logging.error(f"Error fixing address fields: {str(e)}")
        raise

if __name__ == "__main__":
    logging.info("Starting address field fix...")
    result = fix_address_fields()
    logging.info("Address field fix completed!") 