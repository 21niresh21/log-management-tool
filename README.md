# Log Management Tool

A desktop application for managing SSH devices and downloading log files.

## Features

- **Device Management**: Add, edit, and delete SSH device configurations
- **Connection Testing**: Test SSH connections to verify device credentials
- **Log Download**: Download log files from remote devices via SSH
- **Smart File Detection**: Automatically finds .log files (excluding .log.gz) in directories
- **Modern UI**: Clean, card-based interface built with Material-UI
- **SQLite Database**: Local storage for device configurations

## Architecture

### Backend (Python)
- **FastAPI**: REST API server
- **SQLite**: Database for storing device information
- **Paramiko**: SSH client for remote operations
- **PyWebView**: Desktop window wrapper

### Frontend (React/Next.js)
- **Next.js**: React framework with static export
- **Material-UI (MUI) v7**: Component library
- **TypeScript**: Type-safe development

## Installation

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (optional but recommended):
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# or
source venv/bin/activate  # Linux/Mac
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Install dependencies:
```bash
npm install
```

3. Build the frontend:
```bash
npm run build
```

## Running the Application

### Development Mode

**Backend:**
```bash
cd backend
python dev.py
```

**Frontend (in a separate terminal):**
```bash
cd frontend
npm run dev
```

Then open http://localhost:3000 in your browser.

### Production Mode

After building the frontend:
```bash
cd backend
python main.py
```

## Usage

### Adding a Device

1. Click the "Add Device" button
2. Fill in the device details:
   - **Name**: A friendly name for the device
   - **IP Address**: The device's IP address
   - **Username**: SSH username
   - **Password**: SSH password
   - **Log Location**: Full path to log file or directory
     - If a directory is provided, the tool will find the first `.log` file (excluding `.log.gz`)
     - If a file path is provided, that specific file will be downloaded

3. Click "Add Device" to save

### Testing Connection

Click the "Test Connection" button on any device card to verify SSH credentials and connectivity.

### Downloading Logs

Click the "Download Log" button to download the log file from the remote device. The file will be saved to your downloads folder.

### Editing/Deleting Devices

- Click the **Edit** icon to modify device details
- Click the **Delete** icon to remove a device

## Database

The SQLite database is stored at:
- **Development**: `backend/database/devices.db`
- **Production**: `~/.log-management-tool/devices.db`

### Schema

**devices** table:
- `id` - Primary key
- `name` - Device name
- `ip_address` - Device IP
- `username` - SSH username
- `password` - SSH password (stored in plain text - consider encryption for production)
- `log_location` - Path to log file/directory
- `created_at` - Timestamp
- `updated_at` - Timestamp

## API Endpoints

- `GET /devices` - Get all devices
- `GET /devices/{id}` - Get device by ID
- `POST /devices` - Create a new device
- `PUT /devices/{id}` - Update a device
- `DELETE /devices/{id}` - Delete a device
- `POST /devices/test-connection` - Test SSH connection
- `POST /devices/{id}/download-log` - Download log file

## Security Considerations

⚠️ **Important**: Passwords are currently stored in plain text in the database. For production use, consider:
- Implementing password encryption
- Using SSH keys instead of passwords
- Adding user authentication to the application
- Implementing role-based access control

## Clean Code Practices

This project follows clean code principles:

- **Separation of Concerns**: Clear separation between database, services, and API layers
- **Single Responsibility**: Each module has a single, well-defined purpose
- **DRY (Don't Repeat Yourself)**: Reusable components and utilities
- **Type Safety**: TypeScript for frontend, type hints for Python backend
- **Error Handling**: Comprehensive error handling and user feedback
- **Scalability**: Modular architecture allows easy addition of new features

## Future Enhancements

- [ ] Log filtering and parsing
- [ ] Scheduled log downloads
- [ ] Multiple device selection for batch operations
- [ ] SSH key-based authentication
- [ ] Log analysis and visualization
- [ ] Export device configurations
- [ ] Password encryption
- [ ] User authentication

## License

MIT
