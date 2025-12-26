# Ensure AWS credentials are set in your environment
if [ -z "$AWS_ACCESS_KEY_ID" ] || [ -z "$AWS_SECRET_ACCESS_KEY" ]; then
    echo "Error: AWS_ACCESS_KEY_ID and AWS_SECRET_ACCESS_KEY must be set."
    exit 1
fi

# Create folder with today's date
TODAY=$(date +%Y%m%d)
DEST_FOLDER="$HOME/Documents/hireart_databases/s3_$TODAY"
mkdir -p "$DEST_FOLDER"

# Get the most recent files for each prefix
OFFERS=$(aws s3 ls s3://hireart-snorkel --recursive --region us-east-1 | grep "Snorkel_Offers" | sort -k1,2 | tail -n 1 | awk '{print $4}')
ASSIGNMENTS=$(aws s3 ls s3://hireart-snorkel --recursive --region us-east-1 | grep "Snorkel_Assignments" | sort -k1,2 | tail -n 1 | awk '{print $4}')
PAYMENTS=$(aws s3 ls s3://hireart-snorkel --recursive --region us-east-1 | grep "Snorkel_Payments" | sort -k1,2 | tail -n 1 | awk '{print $4}')

# Download and unzip each file
for file in "$OFFERS" "$ASSIGNMENTS" "$PAYMENTS"; do
  if [ -n "$file" ]; then
    echo "Downloading $file..."
    aws s3 cp "s3://hireart-snorkel/$file" "$DEST_FOLDER/" --region us-east-1
    
    echo "Unzipping $file..."
    unzip -o "$DEST_FOLDER/$(basename "$file")" -d "$DEST_FOLDER"
    
    # Optional: remove the zip file after extraction
    # rm "$DEST_FOLDER/$(basename "$file")"
  fi
done

echo "All files downloaded and extracted to $DEST_FOLDER"
