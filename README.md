# AI-Assistant

A professional-grade AI-powered assistant for speaker verification and speech processing, built with modularity and extensibility in mind.

## Features

- **Speaker Verification**: Advanced speaker recognition using state-of-the-art models (ECAPA, Zipformer).
- **Speech Processing Engine**: Modular architecture for speech-to-text, speaker embedding, and classification.
- **Web Interface**: User-friendly web UI for interaction and demonstration.
- **Extensible Data Handling**: Easily add new data sources and models.
- **Pre-trained Models**: Includes ECAPA and Zipformer models for immediate use.

## Project Structure

```
├── app.py                  # Main application entry point
├── app_backup_here.py      # Backup of main app
├── requirements.txt        # Python dependencies
├── source/
│   ├── main.py             # Core logic
│   ├── main_updatefromhere.py
│   ├── speaker_verification.py
│   ├── speech_engine.py
│   └── data/               # Sample HTML data files
├── models/
│   ├── ecapa/              # ECAPA model files
│   └── zipformers/         # Zipformer model files
├── static/                 # Static assets (JS, CSS)
├── templates/              # HTML templates
└── README.md               # Project documentation
```

## Getting Started

### Prerequisites
- Python 3.8+
- Recommended: Create a virtual environment

### Installation
1. Clone the repository:
   ```bash
   git clone https://github.com/vannha2004/AI-Assistant.git
   cd AI-Assistant
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Application
```bash
python app.py
```
The web interface will be available at `http://localhost:5000` (or as specified in your configuration).

## Models
- **ECAPA**: Located in `models/ecapa/`
- **Zipformer**: Located in `models/zipformers/`

You can add or update models by placing the appropriate files in these directories.

## Folder Details
- **source/**: Core Python modules and data samples
- **models/**: Pre-trained model files
- **static/**: Frontend static files (JS, CSS)
- **templates/**: HTML templates for the web UI

## Contributing
Contributions are welcome! Please open issues or submit pull requests for improvements, bug fixes, or new features.

## License
This project is licensed under the MIT License. See the LICENSE file for details.

## Acknowledgements
- ECAPA and Zipformer model authors
- Open-source community

---
For more information, please refer to the source code and comments.
