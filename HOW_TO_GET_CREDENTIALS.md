# How to Get `credentials.json` from Google (Google Calendar API)

This guide walks you through setting up Google Calendar API credentials so you can use the **GCal Schedule Importer** app on **macOS** or **Windows**.

---

## Step 1: Go to Google Cloud Console

Open your browser and navigate to:
**https://console.cloud.google.com/**

Sign in with your Google account.

---

## Step 2: Create a New Project

1. Click the **project dropdown** at the top-left (next to "Google Cloud").
2. Click **"New Project"**.
3. Enter a project name (e.g., `GCal Schedule Importer`).
4. Click **"Create"**.
5. Wait a few seconds, then select the newly created project from the dropdown.

---

## Step 3: Enable the Google Calendar API

1. In the left sidebar, go to **APIs & Services → Library** (or search "API Library" in the top search bar).
2. Search for **"Google Calendar API"**.
3. Click on it, then click **"Enable"**.

---

## Step 4: Configure the OAuth Consent Screen

1. Go to **APIs & Services → OAuth consent screen**.
2. Select **"External"** as the user type (unless you have a Google Workspace org), then click **"Create"**.
3. Fill in the required fields:
   - **App name**: `GCal Schedule Importer`
   - **User support email**: your email
   - **Developer contact email**: your email
4. Click **"Save and Continue"**.
5. On the **Scopes** page, click **"Add or Remove Scopes"**, search for `Google Calendar API` and check `…/auth/calendar` (full access), then click **"Update"** → **"Save and Continue"**.
6. On the **Test users** page, click **"Add Users"**, enter **your own Gmail address**, then click **"Save and Continue"**.
7. Click **"Back to Dashboard"**.

---

## Step 5: Create OAuth 2.0 Credentials

1. Go to **APIs & Services → Credentials**.
2. Click **"+ Create Credentials"** at the top → select **"OAuth client ID"**.
3. For **Application type**, choose **"Desktop app"**.
4. Give it a name (e.g., `GCal Importer Desktop`).
5. Click **"Create"**.

---

## Step 6: Download `credentials.json`

1. After creation, a dialog will appear showing your Client ID and Client Secret.
2. Click **"Download JSON"** (the download icon ⬇️).
3. The downloaded file will have a long name like `client_secret_XXXX.json`.
4. **Rename** the file to **`credentials.json`**.
5. **Move** it to the correct location depending on your operating system (see below).

---

## Step 7: Place `credentials.json` Next to the App

### 🍎 macOS

1. Open **Finder** and locate the **`GCal Schedule Importer.app`** file.
2. Place `credentials.json` in the **same folder** that contains the `.app` file.
   ```
   📁 Your Folder/
   ├── GCal Schedule Importer.app
   └── credentials.json          ← put it here
   ```

### 🪟 Windows

1. Open **File Explorer** and locate the **`GCal Schedule Importer.exe`** file.
2. Place `credentials.json` in the **same folder** that contains the `.exe` file.
   ```
   📁 Your Folder\
   ├── GCal Schedule Importer.exe
   └── credentials.json          ← put it here
   ```

---

## Step 8: Run the App (First Time)

### 🍎 macOS

1. **Double-click** `GCal Schedule Importer.app` to open it.
2. If macOS blocks the app with *"can't be opened because it is from an unidentified developer"*:
   - Go to **System Settings → Privacy & Security**.
   - Scroll down and click **"Open Anyway"** next to the blocked app message.
   - Or: **Right-click** the app → click **"Open"** → click **"Open"** again in the dialog.
3. A **browser window** will open asking you to sign in to your Google account.
4. You may see a warning: **"This app isn't verified"** — click **"Advanced"** → **"Go to GCal Schedule Importer (unsafe)"**.
5. Grant the requested calendar permissions.
6. Done! A `token.pickle` file is saved automatically — you **won't need to log in again** for future uses.

### 🪟 Windows

1. **Double-click** `GCal Schedule Importer.exe` to open it.
2. If Windows shows *"Windows protected your PC"* (SmartScreen):
   - Click **"More info"**.
   - Click **"Run anyway"**.
3. A **browser window** will open asking you to sign in to your Google account.
4. You may see a warning: **"This app isn't verified"** — click **"Advanced"** → **"Go to GCal Schedule Importer (unsafe)"**.
5. Grant the requested calendar permissions.
6. Done! A `token.pickle` file is saved automatically — you **won't need to log in again** for future uses.

---

## Step 9: Import Your Schedule

After the one-time login, simply:

1. **Double-click** the app to open it.
2. Click **"Browse"** to select your schedule file (`.csv` or `.xlsx`).
   - Both comma-separated (`,`) and semicolon-separated (`;`) CSV files are supported.
   - Files in UTF-8, Windows-1252, or Latin-1 encoding are all accepted.
3. Click **"Import"** — your events will be added to Google Calendar!

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| **"Access blocked: This app's request is invalid"** | Make sure you added your email as a **test user** (see Step 4.6). If you can't find the "Test users" section, try looking under **"Audience"** tab on the OAuth consent screen page. Alternatively, click **"Publish App"** on the consent screen to remove the restriction entirely. |
| **"This app isn't verified" warning in browser** | This is normal for personal projects. Click **"Advanced"** → **"Go to GCal Schedule Importer (unsafe)"** to proceed. |
| **"File not found: credentials.json"** | Ensure the file is named exactly `credentials.json` and is in the same folder as the app. You can also use the **"Browse credentials.json…"** button in the app to locate it. |
| **"CSV is missing columns"** | Make sure your CSV has the required headers: `code`, `name`, `credits`, `group`, `room`, `periods`, `day`, `week_range`. If exporting from Excel, check that the delimiter is comma (`,`) or semicolon (`;`). |
| **"utf-8 codec can't decode byte"** | Re-export your CSV from Excel with **UTF-8 encoding**. Or the app will auto-detect the encoding — make sure you're running the latest version. |
| **Token expired** | Delete `token.pickle` (in the same folder as the app) and open the app again to re-authenticate. |
| **macOS: "App is damaged and can't be opened"** | Open Terminal and run: `xattr -cr /path/to/GCal\ Schedule\ Importer.app` |
| **Windows: App won't open** | Make sure all files from the `dist/` folder are kept together — do not move only the `.exe`. |
