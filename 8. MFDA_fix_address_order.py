#!/usr/bin/env python3
"""
MFDA Advisors Address Field Fix
Fixes rows where Address2 has data but Address1 is empty by moving Address2 to Address1.
Uses original MFDA_advisors.csv as input to avoid processing stale data.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime
import re

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('address_order_fix_log.csv'),
        logging.StreamHandler()
    ]
)

def clean_and_parse_address(address_text):
    """Parse address text into components"""
    if pd.isna(address_text) or address_text.strip() == '':
        return '', '', '', '', '', ''
    
    address_text = str(address_text).strip()
    
    # Common patterns for Canadian addresses
    # Pattern: [Unit/Suite] [Number] [Street Name] [Street Type], [City] [Province] [Postal Code] [Country]
    
    # Extract postal code (Canadian format: A1A 1A1 or A1A1A1)
    postal_pattern = r'\b([A-Z]\d[A-Z]\s?\d[A-Z]\d)\b'
    postal_match = re.search(postal_pattern, address_text, re.IGNORECASE)
    postal_code = postal_match.group(1) if postal_match else ''
    
    # Extract country (CAN or CANADA)
    country_pattern = r'\b(CAN|CANADA)\b'
    country_match = re.search(country_pattern, address_text, re.IGNORECASE)
    country = 'Canada' if country_match else ''
    
    # Remove postal code and country from address for further processing
    remaining_address = address_text
    if postal_match:
        remaining_address = remaining_address.replace(postal_match.group(0), '').strip()
    if country_match:
        remaining_address = remaining_address.replace(country_match.group(0), '').strip()
    
    # Extract province (two-letter codes)
    province_pattern = r'\b(AB|BC|MB|NB|NL|NT|NS|NU|ON|PE|QC|SK|YT)\b'
    province_match = re.search(province_pattern, remaining_address, re.IGNORECASE)
    province = province_match.group(1) if province_match else ''
    
    if province_match:
        remaining_address = remaining_address.replace(province_match.group(0), '').strip()
    
    # Split remaining address by commas
    parts = [part.strip() for part in remaining_address.split(',') if part.strip()]
    
    if not parts:
        return '', '', '', '', postal_code, country
    
    # Last part before province should be city
    city = parts[-1] if parts else ''
    
    # Everything else is street address
    street_parts = parts[:-1] if len(parts) > 1 else parts
    street_address = ', '.join(street_parts) if street_parts else ''
    
    # Try to separate Address1 and Address2 (suite/unit info)
    address1 = ''
    address2 = ''
    
    if street_address:
        # Look for suite/unit patterns
        suite_pattern = r'^(Suite|Unit|#|Apt|Apartment|Floor|Fl)\s*[\d\w-]+\s*[,-]?\s*'
        suite_match = re.search(suite_pattern, street_address, re.IGNORECASE)
        
        if suite_match:
            address2 = suite_match.group(0).strip(' ,-')
            address1 = street_address[suite_match.end():].strip(' ,-')
        else:
            # Check if there's a suite/unit at the end
            suite_pattern_end = r'\s*[,-]\s*(Suite|Unit|#|Apt|Apartment|Floor|Fl)\s*[\d\w-]+\s*$'
            suite_match_end = re.search(suite_pattern_end, street_address, re.IGNORECASE)
            
            if suite_match_end:
                address2 = suite_match_end.group(0).strip(' ,-')
                address1 = street_address[:suite_match_end.start()].strip(' ,-')
            else:
                address1 = street_address
    
    return address1, address2, city, province, postal_code, country

def process_mfda_data():
    """Process MFDA data from original CSV"""
    try:
        # Read original data
        logging.info("Reading original MFDA_advisors.csv...")
        df = pd.read_csv('MFDA_advisors.csv')
        logging.info(f"Loaded {len(df)} records from original file")
        
        # Parse addresses using ContactDB.ca format
        processed_data = []
        
        for idx, row in df.iterrows():
            if idx % 1000 == 0:
                logging.info(f"Processing row {idx+1}/{len(df)}")
            
            advisor_name = str(row.get('advisorName', '')).strip()
            employment_location = str(row.get('employmentLocation', '')).strip()
            nrd_number = row.get('NRD #', '')
            phone_number = str(row.get('phone_number', '')).strip()
            jurisdiction = str(row.get('Jurisdiction', '')).strip()
            original_firm = str(row.get('Original_Firm', '')).strip()
            head_office = str(row.get('Head Office', '')).strip()
            
            # Parse names
            first_name, last_name = '', ''
            if advisor_name and ',' in advisor_name:
                name_parts = advisor_name.split(',', 1)
                last_name = name_parts[0].strip()
                first_name = name_parts[1].strip()
            elif advisor_name:
                # If no comma, try to split by space
                name_parts = advisor_name.strip().split()
                if len(name_parts) >= 2:
                    first_name = name_parts[0]
                    last_name = ' '.join(name_parts[1:])
                else:
                    last_name = advisor_name
            
            # Clean parentheses from names
            first_name = re.sub(r'\([^)]*\)', '', first_name).strip()
            last_name = re.sub(r'\([^)]*\)', '', last_name).strip()
            
            # Parse employment location for address components
            address1, address2, city, province, postal_code, country = clean_and_parse_address(employment_location)
            
            # Extract email (placeholder - would need actual email data)
            email = ''
            
            # Parse phone number
            area_code, phone, phone_display, extension = '', '', '', ''
            if phone_number and phone_number != 'nan':
                # Extract phone components
                phone_clean = re.sub(r'[^\d]', '', phone_number)
                if len(phone_clean) >= 10:
                    area_code = phone_clean[:3]
                    phone = phone_clean[3:10]
                    phone_display = f"({area_code}) {phone[:3]}-{phone[3:]}"
                    if len(phone_clean) > 10:
                        extension = phone_clean[10:]
            
            # Create record
            record = {
                'FirstName': first_name,
                'LastName': last_name,
                'Email': email,
                'AreaCode': float(area_code) if area_code else np.nan,
                'Phone': float(phone_clean) if phone_clean and len(phone_clean) >= 10 else np.nan,
                'PhoneNumber': phone_display,
                'Extension': extension if extension else np.nan,
                'Firm': original_firm,
                'Address1': address1,
                'Address2': address2,
                'City': city,
                'StateProvince': province,
                'Country': country,
                'ZipCode': postal_code,
                'JobTitle': 'Financial Advisor',
                'FirmDisplayName': original_firm
            }
            
            processed_data.append(record)
        
        # Create DataFrame
        result_df = pd.DataFrame(processed_data)
        
        # Fix Address1/Address2 issues
        logging.info("Fixing Address1/Address2 order issues...")
        fixes_made = 0
        
        for idx in result_df.index:
            address1 = result_df.loc[idx, 'Address1']
            address2 = result_df.loc[idx, 'Address2']
            
            # If Address1 is empty but Address2 has data, move Address2 to Address1
            if (pd.isna(address1) or address1 == '') and (pd.notna(address2) and address2 != ''):
                result_df.loc[idx, 'Address1'] = address2
                result_df.loc[idx, 'Address2'] = ''
                fixes_made += 1
                
                if fixes_made <= 10:  # Log first 10 fixes
                    logging.info(f"Fixed row {idx}: Moved '{address2}' from Address2 to Address1")
        
        logging.info(f"Made {fixes_made} Address1/Address2 fixes")
        
        # Save result
        output_file = 'MFDA_advisors_contactdb_cad_address_fixed.csv'
        result_df.to_csv(output_file, index=False)
        logging.info(f"Saved {len(result_df)} records to {output_file}")
        
        # Create validation report
        validation_issues = []
        
        # Check for remaining Address2 without Address1
        problematic_addresses = result_df[
            (result_df['Address1'].isna() | (result_df['Address1'] == '')) & 
            (result_df['Address2'].notna() & (result_df['Address2'] != ''))
        ]
        
        if len(problematic_addresses) > 0:
            logging.warning(f"Still found {len(problematic_addresses)} rows with Address2 but no Address1")
            for idx, row in problematic_addresses.head(10).iterrows():
                validation_issues.append({
                    'Row': idx,
                    'Issue': 'Address2 without Address1',
                    'FirstName': row['FirstName'],
                    'LastName': row['LastName'],
                    'Address1': row['Address1'],
                    'Address2': row['Address2'],
                    'City': row['City']
                })
        
        # Save validation issues
        if validation_issues:
            validation_df = pd.DataFrame(validation_issues)
            validation_df.to_csv('validation_issues_address_fixed.csv', index=False)
            logging.info(f"Saved {len(validation_issues)} validation issues to validation_issues_address_fixed.csv")
        else:
            logging.info("No validation issues found!")
        
        # Summary statistics
        logging.info("\n=== PROCESSING SUMMARY ===")
        logging.info(f"Total records processed: {len(result_df)}")
        logging.info(f"Address fixes made: {fixes_made}")
        logging.info(f"Records with addresses: {len(result_df[result_df['Address1'].notna() & (result_df['Address1'] != '')])}")
        logging.info(f"Records with cities: {len(result_df[result_df['City'].notna() & (result_df['City'] != '')])}")
        logging.info(f"Records with postal codes: {len(result_df[result_df['ZipCode'].notna() & (result_df['ZipCode'] != '')])}")
        logging.info(f"Remaining validation issues: {len(validation_issues)}")
        
        return result_df
        
    except Exception as e:
        logging.error(f"Error processing data: {str(e)}")
        raise

if __name__ == "__main__":
    logging.info("Starting MFDA address field fix processing...")
    result = process_mfda_data()
    logging.info("Processing completed successfully!") 