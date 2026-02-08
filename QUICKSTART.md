# Quick Start Guide

## Starting the Application

### 1. Start the Backend Server

Open a terminal and run:

```bash
cd backend
python dev.py
```

You should see:
```
🔥 Starting in DEVELOPMENT mode with hot reload
📱 Open http://localhost:8000 in your browser
🔄 Changes will auto-reload
INFO:     Application startup complete.
```

### 2. Start the Frontend Development Server

Open a **new terminal** and run:

```bash
cd frontend
npm run dev
```

You should see:
```
▲ Next.js 16.1.6 (Turbopack)
- Local:         http://localhost:3000
✓ Ready
```

### 3. Open the Application

Navigate to **http://localhost:3000** in your web browser.

## Using the Device Management Interface

### Adding Your First Device

1. Click the **"Add Device"** button (top right)
2. Fill in the form:
   - **Device Name**: e.g., "Production Server"
   - **IP Address**: e.g., "192.168.1.100"
   - **Username**: Your SSH username
   - **Password**: Your SSH password
   - **Log Location**: Path to log file or directory
     - File example: `/var/log/app/application.log`
     - Directory example: `/var/log/app/` (will find first .log file)

3. Click **"Add Device"**

### Testing the Connection

1. On the device card, click **"Test Connection"**
2. Wait for the result (green = success, red = failure)
3. If successful, the card will show "Connection successful"

### Downloading Logs

1. Click the **"Download Log"** button on any device card
2. The log file will be downloaded to your browser's download folder
3. If the log location is a directory, the system will automatically find and download the first `.log` file (excluding `.log.gz` files)

### Editing a Device

1. Click the **Edit icon** (pencil) on the device card
2. Modify the fields you want to change
3. Click **"Update"**

### Deleting a Device

1. Click the **Delete icon** (trash) on the device card
2. Confirm the deletion

## Troubleshooting

### Backend won't start
- Make sure Python dependencies are installed: `pip install -r requirements.txt`
- Check if port 8000 is already in use
- Check for error messages in the terminal

### Frontend won't start
- Make sure Node modules are installed: `npm install`
- If port 3000 is in use, quit other Next.js processes
- Delete `.next` folder and try again: `rm -rf .next` (Linux/Mac) or `Remove-Item .next -Recurse -Force` (Windows PowerShell)

### Connection Test Fails
- Verify the IP address is correct and reachable
- Check username and password are correct
- Ensure SSH is enabled on the remote device
- Check firewall settings (port 22 should be open)

### Log Download Fails
- Test the connection first
- Verify the log location path is correct
- If using a directory path, ensure at least one `.log` file exists
- Check file permissions on the remote device

## Features

✅ **Add/Edit/Delete devices**
✅ **Test SSH connections**
✅ **Download log files**
✅ **Smart .log file detection in directories**
✅ **Responsive card-based UI**
✅ **Real-time connection status**
✅ **Form validation**

## Next Steps

Once you're comfortable with the basics, you can:
- Add multiple devices
- Organize devices by naming conventions
- Set up automated log collection (future feature)
- Implement log filtering (future feature)

Enjoy using the Log Management Tool! 🚀
