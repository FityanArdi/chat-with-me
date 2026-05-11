# Chat With Me — Document QA Chatbot

A Streamlit-based Document-QA chatbot (NotebookLM clone) that allows you to upload documents and ask questions about them using Google's Gemini API.

![Chat With Me](https://img.shields.io/badge/Streamlit-1.28+-red?logo=streamlit)
![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![Gemini](https://img.shields.io/badge/Gemini-API-purple?logo=google)

## Features

- 📄 **Multi-format Support**: Upload PDF, TXT, CSV, and DOCX files
- 🔍 **Intelligent QA**: Ask questions and get answers based on your documents
- 📚 **Citations**: Answers include source references with document names and page numbers
- 💬 **Streaming Responses**: Real-time answer generation
- 🎨 **Beautiful UI**: Dark slate theme matching modern design standards
- 🚀 **Cloud Ready**: Deploy to Streamlit Community Cloud

## Screenshots

### Document Upload
![Sidebar](https://via.placeholder.com/400x600?text=Document+Library+Sidebar)

### Chat Interface
![Chat](https://via.placeholder.com/800x600?text=Chat+Interface)

## Quick Start

### 1. Clone or Download

```bash
cd chat-with-me
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Set Up API Key

**Option A: Local Development**

Copy `.env.example` to `.env`:
```bash
cp .env.example .env
```

Edit `.env` and add your Gemini API key:
```
GEMINI_API_KEY=AIzaSyDGkZadcMUIDHpH9DZ628adAb-4v3HDerY
```

Get your API key from: https://makersuite.google.com/app/apikey

**Option B: Streamlit Cloud**

Skip this step - you'll add the API key in the Streamlit Cloud dashboard during deployment.

### 4. Run the App

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`

## Deployment

### Streamlit Community Cloud

1. **Push your code to GitHub**
   ```bash
   git init
   git add .
   git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/yourusername/chat-with-me.git
   git push -u origin main
   ```

2. **Deploy to Streamlit Cloud**
   - Go to https://share.streamlit.io
   - Click "New app"
   - Connect your GitHub repository
   - Select `chat-with-me/app.py` as the main file
   - In the "Secrets" section, add:
     ```
     GEMINI_API_KEY=your_actual_api_key_here
     ```
   - Click "Deploy"

3. **Your app is live!** 🎉

## Project Structure

```
chat-with-me/
├── app.py                  # Main Streamlit application
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variables template
├── .streamlit/
│   └── config.toml         # Streamlit configuration
└── README.md               # This file
```

## Configuration

### Change Gemini Model

Edit `app.py` and modify the `GEMINI_MODEL` constant:

```python
# Available models (without 'models/' prefix):
# - gemini-1.5-flash (default, fast)
# - gemini-1.5-pro (higher quality)
# - gemini-pro (stable, widely available)
# - gemini-flash (alternative fast model)

GEMINI_MODEL = "gemini-1.5-flash"
```

The app includes automatic fallback to alternative models if the primary model is unavailable. If all models fail, the app will display the available models for your API key.

### Adjust File Size Limit

Edit `app.py` and modify the `MAX_FILE_SIZE_MB` constant:

```python
MAX_FILE_SIZE_MB = 50  # Default: 50MB
```

## Usage

1. **Upload Documents**: Click the upload area or drag and drop files
2. **Wait for Processing**: Documents are processed and indexed
3. **Ask Questions**: Type your question in the chat input
4. **Get Answers**: Receive answers with source citations
5. **Start New Chat**: Click "New Chat" to clear conversation history

## Supported File Types

| Format | Extension | Max Size |
|--------|-----------|----------|
| PDF | `.pdf` | 50MB |
| Text | `.txt` | 50MB |
| CSV | `.csv` | 50MB |
| Word | `.docx` | 50MB |

## Troubleshooting

### Model Not Found Error (404)

If you see "models/gemini-1.5-flash is not found":

**Solution 1: Use a different model**
Edit `app.py` and change:
```python
GEMINI_MODEL = "models/gemini-pro"  # More widely available
```

**Solution 2: Check API access**
- Ensure your Gemini API key is valid
- Verify you have access to the Gemini API
- Some models may not be available in all regions

**Solution 3: Check google-generativeai version**
```bash
pip install --upgrade google-generativeai
```

### API Key Error

If you see "Gemini API Key Not Found":
- **Local**: Make sure `.env` file exists with valid `GEMINI_API_KEY`
- **Cloud**: Check Secrets in Streamlit Cloud dashboard

### File Upload Issues

- Check file size is under 50MB
- Verify file format is supported
- Try re-uploading the file

### Response Errors

- Check your Gemini API quota
- Verify documents have extractable text
- Try with shorter documents
- Check if the model is available in your region

## Development

### Adding New File Types

To add support for a new file type:

1. Add extraction function in `app.py` (e.g., `extract_text_from_xlsx`)
2. Update `process_uploaded_file()` to handle the new type
3. Add the extension to `st.file_uploader()` type list
4. Update `get_file_icon_color()` and `get_file_icon_svg()`

### Customizing the UI

Edit the `inject_custom_css()` function in `app.py` to modify:
- Colors
- Fonts
- Layout
- Animations

## License

MIT License - feel free to use this project for personal or commercial purposes.

## Credits

- Built with [Streamlit](https://streamlit.io)
- Powered by [Google Gemini API](https://ai.google.dev/)
- Design inspired by [NotebookLM](https://notebooklm.google.com/)

## Support

For issues or questions:
- Open an issue on GitHub
- Check the [Streamlit documentation](https://docs.streamlit.io)
- Review [Gemini API docs](https://ai.google.dev/docs)

---

**Made with ❤️ using Streamlit and Gemini**
