import os
import sys
import time
import requests

# We read directly from the live API instead of a local Excel file
BASE_URL = "https://jf-renters-agreement-dhd3ezggdphvbpga.ukwest-01.azurewebsites.net"
ADMIN_KEY = os.environ.get("ADMIN_KEY", "keys") 
DELAY = 0.5  # Half a second pause to avoid rate limits

def main():
    print("-" * 50)
    print("Starting Cloud-based secure, slow-sync process...")
    print("-" * 50)

    # 1. Fetch all documents from the JSON API
    docs_url = f"{BASE_URL}/api/admin/documents?key={ADMIN_KEY}"
    print("Fetching documents list from API...")
    try:
        resp = requests.get(docs_url, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        docs = data.get("documents", [])
        print(f"✅ Found {len(docs)} documents.")
    except Exception as e:
        print(f"❌ Failed to fetch documents list: {e}")
        return

    success_count = 0
    skip_count = 0
    error_count = 0

    # 2. Loop through documents slowly
    for idx, doc in enumerate(docs, 1):
        doc_id = doc.get("document_id")
        status = (doc.get("status") or "").strip().lower()

        if not doc_id:
            continue

        # Skip already signed docs to save time
        if status == "signed":
            print(f"Row {idx}: Skipping doc {doc_id[:8]}... (Already Signed)")
            skip_count += 1
            continue

        # Call the single-sync endpoint on Azure
        sync_url = f"{BASE_URL}/api/admin/sync-sendgrid/{doc_id}?key={ADMIN_KEY}"
        
        print(f"Row {idx}: Syncing doc {doc_id[:8]}... ", end="", flush=True)
        
        try:
            sync_resp = requests.post(sync_url, timeout=15)
            if sync_resp.status_code == 200:
                sync_data = sync_resp.json()
                action = sync_data.get("action", "unknown")
                print(f"✅ Success ({action})")
                success_count += 1
            else:
                print(f"❌ Failed (Status {sync_resp.status_code}: {sync_resp.text[:100]})")
                error_count += 1
        except Exception as e:
            print(f"❌ Error ({str(e)[:50]})")
            error_count += 1

        # Pause to prevent SendGrid from panicking
        time.sleep(DELAY)

    print("-" * 50)
    print("Cloud Sync Complete!")
    print(f"✅ Synced: {success_count}")
    print(f"⏭️ Skipped (Signed): {skip_count}")
    print(f"❌ Errors: {error_count}")
    print("-" * 50)

if __name__ == "__main__":
    main()
