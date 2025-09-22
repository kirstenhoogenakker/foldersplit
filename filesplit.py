# -------------------------------------------------------------------------------- NOTEBOOK-CELL: CODE
# Dataiku Python Recipe: Azure Folder Splitting
import dataiku
import pandas as pd
import os
from io import StringIO, BytesIO

# Get the input managed folder
input_folder = dataiku.Folder("test_folder") ## change this for input folder

# Get all paths in the folder
all_paths = input_folder.list_paths_in_partition()

# Organize files by subfolder
subfolder_files = {}

for path in all_paths:
    # Skip directories and non-data files - I think all files are csvs or xlsx?
    if path.endswith('/') or not (path.lower().endswith('.csv') or path.lower().endswith('.xlsx')):
        continue
    
    # Extract subfolder name (remove leading slash)
    clean_path = path.lstrip('/')
    path_parts = clean_path.split('/')
    
    if len(path_parts) < 2:  # Skip files in root
        continue
    
    subfolder_name = path_parts[0].strip()
    if not subfolder_name:  # Skip empty names
        continue
    
    if subfolder_name not in subfolder_files:
        subfolder_files[subfolder_name] = []
    
    subfolder_files[subfolder_name].append(path)

# Process each subfolder
subfolder_dataframes = {}

for subfolder_name, file_paths in subfolder_files.items():
    subfolder_dataframes[subfolder_name] = []
    
    for file_path in file_paths:
        try:
            # Read file content from Azure
            with input_folder.get_download_stream(file_path) as stream:
                file_content = stream.read()
            
            filename = os.path.basename(file_path)
            
            # Load based on file extension
            if file_path.lower().endswith('.csv'):
                df = pd.read_csv(StringIO(file_content.decode('utf-8')))
            elif file_path.lower().endswith('.xlsx'):
                df = pd.read_excel(BytesIO(file_content))
            
            df['source_filename'] = filename
            subfolder_dataframes[subfolder_name].append(df)
            
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            continue

# Create output datasets -- THIS WILL NEED TO BE DONE ON THE RECIPE LEVEL TO ADD THE DATASETS
dataset_name_mapping = {
    'Sales': 'sales',
    'HR': 'hr', 
    'Marketing': 'marketing'
}

for subfolder_name, df_list in subfolder_dataframes.items():
    if not df_list:
        continue
    
    # Combine all dataframes
    combined_df = pd.concat(df_list, ignore_index=True)
    
    # Get output dataset name
    if subfolder_name in dataset_name_mapping:
        output_dataset_name = dataset_name_mapping[subfolder_name]
    else:
        output_dataset_name = subfolder_name.lower().replace(' ', '_')
    
    try:
        output_dataset = dataiku.Dataset(output_dataset_name)
        output_dataset.write_with_schema(combined_df)
        print(f"Created dataset '{output_dataset_name}' with {len(combined_df)} rows from {len(df_list)} files")
        
    except Exception as e:
        print(f"Error creating dataset '{output_dataset_name}': {e}")

print("Processing complete!")
