# AI Interview Agent

An intelligent, voice-first interview agent designed for conversational admissions interviews. This project demonstrates advanced AI capabilities including speech-to-text, natural language processing, and text-to-speech synthesis.

## Features

- **Voice-First Interface**: Natural conversation through speech recognition and synthesis
- **Intelligent Question Generation**: Context-aware questions based on conversation flow
- **Multi-Format Export**: Save interview data as both JSON and CSV formats
- **Real-time Transcription**: Live speech-to-text conversion during interviews
- **Professional TTS**: High-quality text-to-speech using ElevenLabs API
- **Web Interface**: Modern, responsive web application for easy access
- **Session Management**: Persistent storage and retrieval of interview sessions

## Project Structure

```
AI Engineer/
├── agent/                 # Core AI agent functionality
│   ├── interview_flow.py  # Interview logic and topic management
│   ├── llm.py            # Language model integration
│   ├── session.py        # Session logging and data management
│   ├── stt.py            # Speech-to-text processing
│   └── tts.py            # Text-to-speech synthesis
├── web/                   # Web application
│   ├── server.py         # FastAPI backend server
│   └── static/           # Frontend assets
│       ├── index.html    # Main application interface
│       ├── script.js     # Frontend logic
│       └── styles.css    # Application styling
├── ui/                    # Desktop application interface
├── tools/                 # Utility scripts and testing
├── data/                  # Session data storage
├── main.py               # Main application entry point
└── requirements.txt      # Python dependencies
```

## Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/kush1311/Interview-AI.git
   cd Interview-AI
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables** (optional):
   ```bash
   # For ElevenLabs TTS (optional)
   export ELEVENLABS_API_KEY="your_api_key_here"
   export ELEVENLABS_VOICE_ID="your_voice_id_here"
   ```

## Usage

### Web Application

1. **Start the server**:
   ```bash
   python web/server.py
   ```

2. **Open your browser** and navigate to `http://localhost:8000`

3. **Start an interview session**:
   - Click "Start" to begin
   - Use "Answer" to respond to questions
   - Click "Finish" when complete

4. **Download your data**:
   - Session data is automatically saved as both JSON and CSV
   - Use the download buttons to save files locally

### Desktop Application

```bash
python main.py
```

## API Endpoints

- `POST /api/start` - Start a new interview session
- `GET /api/next_question` - Get the next question for a topic
- `POST /api/answer` - Submit an audio answer
- `POST /api/finalize` - Complete the interview and generate summary
- `GET /api/download_csv` - Download session data as CSV
- `GET /api/download_json` - Download session data as JSON
- `GET /api/tts` - Text-to-speech conversion

## Data Export Formats

### CSV Format
The CSV export includes:
- Session information (ID, start/end times)
- Conversation log with turn numbers
- Interview summary in structured format
- Timestamps for each interaction

### JSON Format
The JSON export includes:
- Complete session metadata
- Full conversation transcript
- Structured interview summary
- Raw turn data with timestamps

## Technologies Used

- **Backend**: FastAPI, Python 3.8+
- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **AI/ML**: OpenAI GPT models, Whisper speech recognition
- **TTS**: ElevenLabs API
- **Audio Processing**: Pydub, WebRTC
- **Data Formats**: JSON, CSV

## Configuration

### Environment Variables

- `ELEVENLABS_API_KEY`: API key for ElevenLabs TTS service
- `ELEVENLABS_VOICE_ID`: Voice ID for TTS (default: Rachel)
- `OPENAI_API_KEY`: OpenAI API key for language models

### Customization

- Modify `agent/interview_flow.py` to change interview topics
- Adjust TTS settings in `web/server.py`
- Customize UI styling in `web/static/styles.css`

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- OpenAI for language models and speech recognition
- ElevenLabs for high-quality text-to-speech
- FastAPI for the modern web framework
- The open-source community for various supporting libraries

## Support

For questions or support, please open an issue on GitHub or contact the development team.

---

**Note**: This project is designed for educational and demonstration purposes. Ensure compliance with relevant privacy and data protection regulations when using in production environments.
