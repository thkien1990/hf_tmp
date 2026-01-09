import pandas as pd
import re
import numpy as np

def clean_text(text):
    """Remove newline characters and clean text for CSV display"""
    if pd.isna(text) or not text:
        return ""
    
    # Convert to string and remove newlines, tabs, and extra spaces
    cleaned = str(text).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    # Remove multiple spaces
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def extract_street_address_final(location_str):
    """Extract the actual street address with comprehensive handling of all patterns"""
    if pd.isna(location_str) or not location_str:
        return ""
    
    location = clean_text(location_str)
    
    # Remove common metadata patterns first but preserve the address
    # Remove Caisse Desjardins codes but keep the street address
    location = re.sub(r',\s*C\.D\.\s+[^,]+\s*\([^)]+\)', '', location)
    location = re.sub(r',\s*Caisse Desjardins[^,]+\s*\([^)]+\)', '', location)
    
    # Remove transit codes
    location = re.sub(r',\s*Transit\s+\d+', '', location)
    location = re.sub(r'\s*\(Transit:?\s*\d+\)', '', location)
    location = re.sub(r'\s*\(Tr:\s*\d+\)', '', location)
    
    # Split by commas to get address parts
    parts = [part.strip() for part in location.split(',')]
    
    if not parts:
        return ""
    
    # Enhanced logic to handle number ranges and complex patterns
    if len(parts) >= 2:
        first_part = parts[0].strip()
        second_part = parts[1].strip()
        
        # Case 1: Number range + street name (e.g., "3-135, Rte 148")
        if (re.match(r'^\d+-\d+[A-Z]?$', first_part) and 
            re.search(r'(Rte|Route|avenue|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr)', second_part, re.IGNORECASE)):
            return f"{first_part} {second_part}"
        
        # Case 2: Simple number + street name (e.g., "915, 12e Avenue")
        if (re.match(r'^\d+[A-Z]?$', first_part) and 
            re.search(r'(avenue|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr)', second_part, re.IGNORECASE)):
            return f"{first_part} {second_part}"
        
        # Case 3: Suite/Unit number + street address (e.g., "Suite 200, 123 Main St")
        if (re.match(r'^(Suite|STE|Bureau|Unit|Apt|Floor|#)\s*\d+[A-Z]?$', first_part, re.IGNORECASE) and
            re.search(r'\d+.*?(avenue|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr)', second_part, re.IGNORECASE)):
            return second_part  # Return the street address part, suite goes to Address2
        
        # Case 4: Building number + street name already combined in first part
        if re.search(r'^\d+.*?(avenue|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr)', first_part, re.IGNORECASE):
            return first_part
        
        # Case 5: Complex address with building name + street (e.g., "Le Germain Office Tower, Suite #601 - 110 - 9th Ave. SW")
        if len(parts) >= 3:
            third_part = parts[2].strip()
            # Check if third part contains street address
            if re.search(r'\d+.*?(avenue|ave|street|st|road|rd|drive|dr)', third_part, re.IGNORECASE):
                # Combine first part (building) with third part (street)
                return f"{first_part}, {third_part}"
    
    # Handle single part addresses
    first_part = parts[0].strip()
    
    # Remove suite/unit prefixes from the address
    original_first = first_part
    first_part = re.sub(r'^(Suite|STE|Bureau|Unit|Apt|Floor|#)\s*\d+[A-Z]?\s*,?\s*', '', first_part, flags=re.IGNORECASE)
    
    # If first part was just a suite number and we removed it, try the next part
    if not first_part and len(parts) > 1:
        first_part = parts[1].strip()
    
    # If it's a number range or lone number, try to find street name in next parts
    if (re.match(r'^\d+(-\d+)?[A-Z]?$', first_part) and len(parts) > 1):
        for i in range(1, len(parts)):
            next_part = parts[i].strip()
            # Remove any institutional info
            next_part = re.sub(r'\s*\([^)]+\)', '', next_part)
            next_part = re.sub(r'\s*C\.D\..*', '', next_part)
            next_part = re.sub(r'\s*Caisse.*', '', next_part)
            
            # Check if this part contains street indicators
            if (next_part and 
                re.search(r'(Rte|Route|avenue|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr)', next_part, re.IGNORECASE) and
                not re.match(r'^[A-Z]{2}\s', next_part)):  # Not a province code
                return f"{first_part} {next_part}".strip()
    
    # If we still have a good address, return it
    if first_part and len(first_part) > 2:
        return first_part
    
    return ""

def extract_suite_info_final(original_address):
    """Extract suite/unit information that should go in Address2"""
    if pd.isna(original_address) or not original_address:
        return ""
    
    address = clean_text(original_address)
    
    # Patterns for suite/unit information
    suite_patterns = [
        r'(Suite|STE|Bureau|Unit|Apt|Apartment)\s*[#]?\s*\d+[A-Z]?',
        r'#\d+[A-Z]?(?=\s|,|$)',  # Only match # followed by number at word boundary
        r'(Floor|Level|Étage)\s+\d+',
    ]
    
    for pattern in suite_patterns:
        match = re.search(pattern, address, re.IGNORECASE)
        if match:
            return match.group(0).strip()
    
    return ""

def is_valid_address_final(address_str):
    """Validate if an address looks legitimate with stricter checks"""
    if not address_str or len(address_str.strip()) < 3:
        return False
    
    address = address_str.strip()
    
    # Reject obviously invalid patterns
    invalid_patterns = [
        r'^Team\s+(One|Two|Three|Four|Five|Six|Seven|Eight|Nine|Ten)$',  # Just team names
        r'^Royal Direct Call Centre$',      # Just call centre
        r'^Virtual$',                       # Just "Virtual"
        r'^VIRTUAL\([A-Z]{2}\)$',          # Virtual with province
        r'^[A-Z]\d[A-Z]\s*\d[A-Z]\d$',     # Postal codes
        r'^(Suite|Bureau|Unit|Apt)\s*\d+$', # Just suite numbers
        r'^\d{1,4}(-\d+)?$',               # Just numbers or number ranges without street
        r'^[A-Z]{2,3}\s*\d+$',            # Province codes with numbers
    ]
    
    for pattern in invalid_patterns:
        if re.search(pattern, address, re.IGNORECASE):
            return False
    
    # Must contain some indication of being a street address
    # Either have a street type word, or be a reasonably long descriptive text
    has_street_indicator = bool(re.search(r'(avenue|ave|autoroute|boulevard|boul|rue|street|st|road|rd|drive|dr|place|pl|court|ct|crescent|cres|way|circle|cir|route|rte)', address, re.IGNORECASE))
    is_building_name = len(address) > 10 and not re.match(r'^\d', address)  # Building names like "Le Germain Office Tower"
    
    if not has_street_indicator and not is_building_name:
        return False
    
    return True

def parse_advisor_name(advisor_name):
    """Parse advisor name into first name and last name"""
    if pd.isna(advisor_name) or not advisor_name.strip():
        return "", ""
    
    name = clean_text(advisor_name)
    
    # Handle format: "LAST, First (Middle)" or "LAST, First"
    if ',' in name:
        parts = name.split(',', 1)
        last_name = parts[0].strip().strip('"')
        first_part = parts[1].strip().strip('"')
        
        # Remove parentheses content (middle names)
        first_part = re.sub(r'\([^)]*\)', '', first_part).strip()
        
        # Handle multiple first names
        first_names = first_part.split()
        if first_names:
            first_name = first_names[0]
        else:
            first_name = first_part
            
        return first_name, last_name
    else:
        # Fallback for names without comma
        name_parts = name.strip('"').split()
        if len(name_parts) >= 2:
            return name_parts[0], ' '.join(name_parts[1:])
        elif len(name_parts) == 1:
            return name_parts[0], ""
        else:
            return "", ""

def parse_phone_number(phone_str):
    """Parse phone number and extract area code, full number, and formatted number"""
    if pd.isna(phone_str) or not phone_str:
        return "", "", ""
    
    phone_clean = clean_text(phone_str)
    
    # Remove all non-digit characters to get raw number
    digits_only = re.sub(r'[^\d]', '', phone_clean)
    
    if len(digits_only) >= 10:
        # Extract area code (first 3 digits)
        area_code = digits_only[:3]
        
        # Full phone number (10 digits)
        if len(digits_only) >= 10:
            full_number = digits_only[:10]
            # Format as (XXX) XXX-XXXX
            formatted_number = f"({area_code}) {digits_only[3:6]}-{digits_only[6:10]}"
        else:
            full_number = digits_only
            formatted_number = phone_clean
            
        return area_code, full_number, formatted_number
    else:
        return "", digits_only, phone_clean

def is_valid_city(city_candidate):
    """Validate if a string looks like a valid city name"""
    if not city_candidate or len(city_candidate.strip()) == 0:
        return False
    
    city = city_candidate.strip()
    
    # Invalid patterns that shouldn't be cities
    invalid_patterns = [
        r'^(Suite|STE|Bureau|Unit|Apt|Apartment|Floor|Level)\s*[#]?\s*\d+',
        r'^#\d+',
        r'^P\.?\s*O\.?\s*Box',
        r'^C\.P\.\s*\d+',
        r'^RR\s*#?\d+',
        r'^BLDG\s+\d+',
        r'^Building\s+\d+',
        r'^\d+[A-Z]?\s*(Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Boulevard|Blvd|Lane|Ln)',
        r'^\d{3,}$',  # Just numbers
        r'^[A-Z]\d[A-Z]\s*\d[A-Z]\d$',  # Postal codes
        r'FCDQ\s*-',  # Financial codes
        r'C\.D\.\s*(de|des|du)',  # Caisse Desjardins codes
        r'Caisse\s+Desjardins',
        r'\(\d{3}-\d{5}-\d{2}\)',  # Codes in parentheses
        r'^\d+\s*(Financial|Capilano|Centre|Plaza|Tower|Building)',
        r'Business$',
        r'Dealer$',
        r'Division$'
    ]
    
    # Check against invalid patterns
    for pattern in invalid_patterns:
        if re.search(pattern, city, re.IGNORECASE):
            return False
    
    # Valid city characteristics
    # Should be mostly letters, may contain spaces, hyphens, apostrophes, and accented characters
    if not re.match(r'^[A-Za-z\u00C0-\u017F\s\-\'\.]+$', city):
        return False
    
    # Should not be too short or too long
    if len(city) < 2 or len(city) > 50:
        return False
    
    return True

def extract_city_from_location(location_str, province_hint=""):
    """Advanced city extraction using multiple strategies"""
    if pd.isna(location_str) or not location_str:
        return ""
    
    location = clean_text(location_str)
    
    # Common Canadian provinces/territories
    provinces = {
        'ON': 'Ontario', 'BC': 'British Columbia', 'QC': 'Quebec', 'AB': 'Alberta',
        'SK': 'Saskatchewan', 'MB': 'Manitoba', 'NB': 'New Brunswick', 'NS': 'Nova Scotia',
        'PE': 'Prince Edward Island', 'NL': 'Newfoundland and Labrador', 'NT': 'Northwest Territories',
        'YT': 'Yukon', 'NU': 'Nunavut', 'NF': 'Newfoundland'
    }
    
    # Strategy 1: Look for city before province abbreviation
    for prov_abbr in provinces.keys():
        # Pattern: "...City PROV ..." 
        pattern = rf',\s*([A-Za-z\u00C0-\u017F\s\-\'\.]+?)\s+{prov_abbr}\s+'
        match = re.search(pattern, location)
        if match:
            potential_city = match.group(1).strip()
            # Clean up common prefixes that got included
            potential_city = re.sub(r'^(Suite|STE|Bureau|Unit|Apt|Floor|#)\s*\d+[A-Z]?\s*,?\s*', '', potential_city, flags=re.IGNORECASE)
            if is_valid_city(potential_city):
                return potential_city
    
    # Strategy 2: Look for known Canadian cities in the string
    major_cities = [
        'Toronto', 'Montreal', 'Montréal', 'Vancouver', 'Calgary', 'Edmonton', 'Ottawa', 'Winnipeg',
        'Quebec', 'Québec', 'Hamilton', 'Kitchener', 'London', 'Victoria', 'Halifax', 'Oshawa',
        'Windsor', 'Saskatoon', 'Regina', 'St. John\'s', 'Barrie', 'Kelowna', 'Abbotsford',
        'Greater Sudbury', 'Kingston', 'Saguenay', 'Sherbrooke', 'Burnaby', 'Laval', 'Richmond',
        'Markham', 'Vaughan', 'Gatineau', 'Longueuil', 'Mississauga', 'Brampton', 'Surrey',
        'Saint-Lin-Laurentides', 'Saint-Jean-sur-Richelieu', 'Saint-Sauveur', 'Jonquière',
        'Shawville', 'Red Deer', 'Medicine Hat', 'Lethbridge', 'Grande Prairie'
    ]
    
    for city in major_cities:
        if city.lower() in location.lower():
            # Check if it's actually the city and not part of a street name
            city_pattern = rf'\b{re.escape(city)}\b'
            if re.search(city_pattern, location, re.IGNORECASE):
                return city
    
    # Strategy 3: Last resort - split by commas and find the most city-like part
    parts = [part.strip() for part in location.split(',')]
    for part in parts:
        # Skip obvious non-city parts
        if not part or len(part) < 2:
            continue
        
        # Clean prefixes and Caisse Desjardins codes
        cleaned_part = re.sub(r'^(Suite|STE|Bureau|Unit|Apt|Floor|#|P\.?O\.?\s*Box)\s*[#]?\s*\d+[A-Z]?\s*', '', part, flags=re.IGNORECASE).strip()
        cleaned_part = re.sub(r'\s*\([^)]+\)', '', cleaned_part)  # Remove parentheses
        cleaned_part = re.sub(r'\s*C\.D\..*', '', cleaned_part)   # Remove C.D. codes
        
        if is_valid_city(cleaned_part):
            return cleaned_part
    
    return ""

def parse_employment_location_final(location_str):
    """Final parsing with comprehensive address extraction"""
    if pd.isna(location_str) or not location_str:
        return "", "", "", "", ""
    
    location = clean_text(location_str)
    
    # Initialize variables
    address1 = ""
    address2 = ""
    city = ""
    state_province = ""
    zip_code = ""
    
    # Extract postal code first (Canadian format: A1A 1A1)
    postal_match = re.search(r'([A-Z]\d[A-Z]\s*\d[A-Z]\d)', location)
    if postal_match:
        zip_code = postal_match.group(1)
    
    # Extract province
    provinces = {
        'ON': 'Ontario', 'BC': 'British Columbia', 'QC': 'Quebec', 'AB': 'Alberta',
        'SK': 'Saskatchewan', 'MB': 'Manitoba', 'NB': 'New Brunswick', 'NS': 'Nova Scotia',
        'PE': 'Prince Edward Island', 'NL': 'Newfoundland and Labrador', 'NT': 'Northwest Territories',
        'YT': 'Yukon', 'NU': 'Nunavut', 'NF': 'Newfoundland'
    }
    
    for prov_abbr, prov_full in provinces.items():
        if f' {prov_abbr} ' in location or location.endswith(f' {prov_abbr}'):
            state_province = prov_abbr
            break
    
    # Extract city using robust method
    city = extract_city_from_location(location_str, state_province)
    
    # Extract street address using enhanced method
    address1 = extract_street_address_final(location_str)
    
    # Extract suite info
    address2 = extract_suite_info_final(location_str)
    
    # Final validation and cleanup
    if not is_valid_address_final(address1):
        address1 = ""
    
    # Default province if not found
    if not state_province:
        state_province = 'Ontario'  # Default for Canadian context
    
    return address1, address2, city, state_province, zip_code

def generate_email(first_name, last_name, firm_name):
    """Generate email address based on name and firm"""
    if not first_name or not last_name or not firm_name:
        return ""
    
    # Clean firm name for domain
    firm_clean = re.sub(r'[^a-zA-Z0-9\s]', '', firm_name.lower())
    firm_words = firm_clean.split()
    
    # Create domain base
    if len(firm_words) >= 2:
        domain_base = firm_words[0] + firm_words[1]
    elif len(firm_words) == 1:
        domain_base = firm_words[0]
    else:
        domain_base = "company"
    
    # Create email
    email = f"{first_name.lower()}.{last_name.lower()}@{domain_base}.com"
    return email

def process_mfda_advisors_final():
    """Main function with final comprehensive address parsing"""
    
    print("Reading MFDA_advisors.csv...")
    
    try:
        # Read CSV with proper handling of multiline fields
        df = pd.read_csv('MFDA_advisors.csv', quoting=1, skipinitialspace=True)
        print(f"Total records found: {len(df)}")
        
        # Print column names for debugging
        print("Columns found:", df.columns.tolist())
        
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return None
    
    # Create output data
    output_data = []
    validation_issues = []
    address_parsing_log = []
    
    for index, row in df.iterrows():
        try:
            # Parse advisor name
            first_name, last_name = parse_advisor_name(row.get('advisorName', ''))
            
            # Parse phone number
            area_code, phone_number, formatted_phone = parse_phone_number(row.get('phone_number', ''))
            
            # Parse employment location with final comprehensive parsing
            address1, address2, city, state_province, zip_code = parse_employment_location_final(row.get('employmentLocation', ''))
            
            # Log address parsing for review
            original_location = row.get('employmentLocation', '')
            if (re.search(r'^\d+-\d+,', original_location) or 
                'Caisse Desjardins' in original_location or 
                'C.D.' in original_location):
                address_parsing_log.append({
                    'row': index,
                    'original_location': original_location,
                    'parsed_address1': address1,
                    'parsed_address2': address2,
                    'parsed_city': city
                })
            
            # Individual city validation
            if not is_valid_city(city):
                validation_issues.append({
                    'row': index,
                    'original_location': original_location,
                    'invalid_city': city,
                    'corrected_city': ''
                })
                city = ""
            
            # Get firm information
            firm_name = clean_text(row.get('Original_Firm', ''))
            
            # Generate email
            email = generate_email(first_name, last_name, firm_name)
            
            # Create record
            record = {
                'FirstName': first_name,
                'LastName': last_name,
                'Email': email,
                'AreaCode': area_code,
                'Phone': phone_number,
                'PhoneNumber': formatted_phone,
                'Extension': '',  # Not available in source data
                'Firm': firm_name,
                'Address1': address1,
                'Address2': address2,
                'City': city,
                'StateProvince': state_province if state_province else 'Ontario',  # Default to Ontario
                'Country': 'Canada',  # Based on Canadian context
                'ZipCode': zip_code,
                'JobTitle': 'Financial Advisor',  # Based on MFDA context
                'FirmDisplayName': firm_name
            }
            
            output_data.append(record)
            
            # Progress indicator
            if (index + 1) % 1000 == 0:
                print(f"Processed {index + 1} records...")
                
        except Exception as e:
            print(f"Error processing row {index}: {e}")
            continue
    
    # Create output DataFrame
    output_df = pd.DataFrame(output_data)
    
    # Remove records with empty first and last names
    output_df = output_df[(output_df['FirstName'] != '') | (output_df['LastName'] != '')]
    
    # Save to CSV
    output_filename = 'MFDA_advisors_contactdb_cad_final.csv'
    output_df.to_csv(output_filename, index=False)
    
    # Save logs
    if validation_issues:
        issues_df = pd.DataFrame(validation_issues)
        issues_df.to_csv('validation_issues_final.csv', index=False)
        print(f"\nValidation issues logged: {len(validation_issues)} (saved to validation_issues_final.csv)")
    
    if address_parsing_log:
        parsing_df = pd.DataFrame(address_parsing_log)
        parsing_df.to_csv('address_parsing_final_log.csv', index=False)
        print(f"Address parsing operations logged: {len(address_parsing_log)} (saved to address_parsing_final_log.csv)")
    
    print(f"\nProcessing complete!")
    print(f"Total valid records exported: {len(output_df)}")
    print(f"Output file: {output_filename}")
    
    # Display summary statistics
    print("\n=== DATA SUMMARY ===")
    print(f"Records with FirstName: {len(output_df[output_df['FirstName'] != ''])}")
    print(f"Records with LastName: {len(output_df[output_df['LastName'] != ''])}")
    print(f"Records with Email (generated): {len(output_df[output_df['Email'] != ''])}")
    print(f"Records with Phone: {len(output_df[output_df['Phone'] != ''])}")
    print(f"Records with Address1: {len(output_df[output_df['Address1'] != ''])}")
    print(f"Records with Address2: {len(output_df[output_df['Address2'] != ''])}")
    print(f"Records with City: {len(output_df[output_df['City'].notna()])}")
    print(f"Records with Firm: {len(output_df[output_df['Firm'] != ''])}")
    print(f"Records with invalid cities (now null): {len(validation_issues)}")
    print(f"Complex addresses parsed: {len(address_parsing_log)}")
    
    # Show sample of output
    print("\n=== SAMPLE OUTPUT ===")
    if len(output_df) > 0:
        print(output_df.head(5).to_string(index=False))
    
    return output_df

if __name__ == "__main__":
    try:
        result_df = process_mfda_advisors_final()
        if result_df is not None:
            print("\nFinal comprehensive address parsing completed successfully!")
        else:
            print("Script failed to process the file.")
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        import traceback
        traceback.print_exc() 