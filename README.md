# YouTube Search Exporter

A clean, standalone **PyQt6** desktop application for searching YouTube videos via the **YouTube Data API v3** and exporting rich video and channel metadata directly to a formatted **Excel (`.xlsx`)** spreadsheet.

Built for researchers, marketers, analysts, and non-technical users—can be run from Python source or packaged into a standalone executable with PyInstaller.

---

## 📸 Screenshots

![YouTube Search Exporter Main Window](docs/assets/app-preview.png)

<details>
<summary>Built-in API Key Setup Guide</summary>

![How to Get a YouTube Data API v3 Key](docs/assets/help-dialog.png)

</details>

---

## ✨ Features

- **Rich Search Controls**
  - Fetch **5 to 50 results** per query.
  - Sort results by **Relevance**, **Date**, **Rating**, **View Count**, or **Title**.
- **25 Metadata Columns Exported to Excel**
  - **Video data:** URL, Title, Description (truncated at 500 chars), Upload Date & DateTime, Duration (ISO, Seconds, and `MM:SS` / `H:MM:SS`), Captions availability, Category ID, Thumbnail URL, Views, Likes, and Comments.
  - **Channel data:** Channel Name, Channel ID, Channel URL, Custom URL, Description (truncated at 300 chars), Country, Channel Created Date, Subscribers, Total Views, Total Videos, and Channel Thumbnail URL.
- **Formatted `.xlsx` Output**
  - Exports via `pandas` and `openpyxl` with auto-adjusted column widths (capped at 60 characters).
- **Live Results Preview**
  - Preview key columns (Video Title, Channel, Upload Date, Views, Subscribers, Duration) in the app before saving.
- **Responsive UI & Quota Tracking**
  - Runs API calls in a background `QThread` with live progress updates and calculates exact API quota units used per search.
- **Privacy-First (Bring Your Own API Key)**
  - Your YouTube Data API v3 key stays strictly on your machine (optionally saved locally to `~/.youtube_exporter_config.json`) with a Show/Hide toggle.
- **Built-in Help**
  - Includes an in-app **How to Get API Key** dialog and a standalone `docs/YouTube_Search_Exporter_User_Guide.html`.

---

## 📋 Requirements

- **Python 3.9+**
- A free **YouTube Data API v3** key from [Google Cloud Console](https://console.cloud.google.com/)
- Python dependencies listed in `requirements_pyqt.txt`:
  - `PyQt6>=6.5.0`
  - `google-api-python-client>=2.100.0`
  - `pandas>=2.0.0`
  - `openpyxl>=3.1.0`

---

## 🚀 Quick Start (Run from Source)

1. **Clone the repository**
   ```bash
   git clone https://github.com/diptmansingh/youtube-search-exporter.git
   cd youtube-search-exporter
   ```

2. **Install dependencies**
   ```bash
   pip install -r requirements_pyqt.txt
   ```

3. **Run the application**
   ```bash
   python youtube_search_exporter_pyqt.py
   ```

---

## 📦 Building a Standalone Executable

You can package the app into a standalone binary so users don't need Python installed.

### Windows
Run the included build script:
```bat
build_exe.bat
```
This will check Python/pip, install dependencies and PyInstaller if needed, clean previous builds, and output:
```text
dist\YouTubeSearchExporter.exe
```

### macOS / Linux
Run the shell script (it will install dependencies and PyInstaller if needed):
```bash
chmod +x build_mac_linux.sh
./build_mac_linux.sh
```
The executable will be created at `dist/YouTubeSearchExporter`.

---

## 🔑 Getting a YouTube Data API v3 Key

1. Go to the [Google Cloud Console](https://console.cloud.google.com/).
2. Create a new project (or select an existing one).
3. Navigate to **APIs & Services > Library**.
4. Search for **YouTube Data API v3** and click **Enable**.
5. Go to **APIs & Services > Credentials > Create Credentials > API Key**.
6. Copy the generated key and paste it into the **YouTube API Key** field in the app.

### Quota & Limitations
- **Daily Quota:** Google provides **10,000 units/day** by default (resets at midnight Pacific Time).
- **Cost per Search:** Each search uses `100` units for `search.list` + `1` unit per batch of up to 50 videos + `1` unit per batch of up to 50 unique channels (~100 searches/day).
- **Results Limit:** Up to **50 results** per search query.
- **Hidden Subscriber Counts:** Channels that hide their subscriber count will show `0`.

---

## 🛠️ Troubleshooting

### Windows 11 Smart App Control Blocks the App or PyQt6 DLLs
Because the standalone `.exe` (and PyQt6's bundled Qt DLLs) are not signed with a commercial Authenticode certificate, **Windows 11 Smart App Control** may block them with an Application Control policy error (`ImportError: DLL load failed while importing QtWidgets`).
- If you encounter this, check **Windows Security → App & browser control → Smart App Control**. *(Note: On Windows 11, turning Smart App Control Off is permanent until you reset Windows, so only change it if you are comfortable with that tradeoff—or run the app on a Linux/macOS environment or a Windows machine without Smart App Control enforced.)*

---

## 📊 Exported Excel Columns

| Category | Columns |
| :--- | :--- |
| **Video Info** | `Video URL`, `Video Title`, `Video Description`, `Upload Date`, `Upload DateTime`, `Duration (ISO)`, `Duration (Seconds)`, `Duration (Formatted)`, `Has Captions`, `Category ID`, `Thumbnail URL` |
| **Video Stats** | `Video Views`, `Video Likes`, `Video Comments` |
| **Channel Info** | `Channel Name`, `Channel ID`, `Channel URL`, `Custom Channel URL`, `Channel Description`, `Channel Country`, `Channel Created`, `Channel Thumbnail URL` |
| **Channel Stats** | `Channel Subscribers`, `Channel Total Views`, `Channel Total Videos` |

---

## 🛠️ Tech Stack

- **GUI:** PyQt6
- **API Client:** `google-api-python-client` (YouTube Data API v3)
- **Data & Excel Export:** `pandas`, `openpyxl`
- **Packaging:** PyInstaller

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
