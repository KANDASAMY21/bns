# AI-Based BNS Section Recommendation System

An intelligent web application that analyzes crime reports and predicts relevant Bharatiya Nyaya Sanhita (BNS) legal sections using AI-powered analysis.

## 🚀 Features

- **AI-Powered Analysis**: Uses Groq's LLM models for intelligent legal section prediction
- **Rule Engine**: Pre-defined mapping of crime types to legal sections
- **Modern Web Interface**: Professional police-themed dashboard
- **Real-time Processing**: Fast prediction with confidence scores
- **Database Storage**: MongoDB integration for storing predictions
- **Search & Filter**: Advanced search and filtering capabilities
- **Export Functionality**: Export predictions for reporting
- **Responsive Design**: Works on desktop and mobile devices

## 🏗️ System Architecture

```
Frontend Dashboard
        ↓
FastAPI Backend
        ↓
Rule Engine / BNS Section Mapping
        ↓
LLM Validation (Groq API)
        ↓
BNS Section Prediction
        ↓
MongoDB Storage
        ↓
Frontend Result Display
```

## 📋 Prerequisites

- Python 3.11+
- MongoDB Atlas account
- Groq API key
- Git

## 🛠️ Installation

### 1. Clone the Repository

```bash
git clone <repository-url>
cd ipc-bns-ai-system
```

### 2. Create Virtual Environment

```bash
python -m venv venv
# On Windows
venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Environment Configuration

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your configuration
nano .env
```

### 5. Set Up MongoDB Atlas

1. Create a free MongoDB Atlas account
2. Create a new cluster
3. Get your connection string
4. Add it to your `.env` file

### 6. Get Groq API Key

1. Sign up at [Groq Console](https://console.groq.com/)
2. Create an API key
3. Add it to your `.env` file

## 🚀 Running the Application

### Development Mode

```bash
python main.py
```

The application will be available at `http://localhost:8000`

### Production Mode

```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 📁 Project Structure

```
ipc-bns-ai-system/
│
├── main.py                 # FastAPI application entry point
├── database.py             # Database models and connection
├── models.py               # Pydantic data models
├── requirements.txt        # Python dependencies
├── .env.example           # Environment variables template
├── README.md              # This file
│
├── static/                # Static files
│   ├── style.css         # Custom CSS with police theme
│   └── script.js         # Frontend JavaScript
│
├── templates/             # HTML templates
│   ├── index.html        # Main dashboard
│   └── history.html      # History page
│
├── routes/               # API routes
│   └── prediction_routes.py
│
├── services/             # External services
│   ├── groq_service.py   # Groq LLM integration
│   └── mongodb_service.py # MongoDB operations
│
└── utils/                # Utility modules
    └── section_mapping.py # Rule engine
```

## 🎯 Usage

### 1. Submit Crime Report

1. Navigate to the main dashboard
2. Fill in the crime report form:
   - Crime Type (theft, murder, assault, etc.)
   - Case Reference
   - Investigating Officer
   - Location and Details
3. Click "Predict Sections"

### 2. View Results

The system will display:
- Predicted IPC/BNS sections
- Confidence scores
- Legal reasoning
- Crime severity assessment

### 3. History Management

- View all previous predictions
- Search by case reference, officer, or crime type
- Filter by crime type and severity
- Export data for reporting

## 🔧 API Endpoints

### Prediction APIs

- `POST /api/predict-section` - Predict sections for crime report
- `GET /api/history` - Get prediction history
- `GET /api/prediction/{id}` - Get specific prediction
- `DELETE /api/prediction/{id}` - Delete prediction

### Utility APIs

- `GET /api/statistics` - Get system statistics
- `GET /api/sections` - Get available sections
- `GET /api/crime-types` - Get supported crime types
- `GET /api/health` - Health check

## 📊 Input Format

```json
{
  "crimeType": "snatching",
  "caseRef": "142, dtd. 23.02.2025 U/S-392 IPC",
  "caseStatus": "under investigation",
  "officer": "SI U.K. SAHU",
  "stolenAmt": "48931",
  "timeofTheft": "19.00 P.M.",
  "dateOfTheft": "2025-02-23",
  "address": "Whatsapp Test PS",
  "details": "Whatsapp Test PS | 142, dtd. 23.02.2025 U/S-392 IPC | SI U.K. SAHU | 48931"
}
```

## 📈 Output Format

```json
{
  "crime_category": "Robbery/Snatching",
  "predicted_sections": [
    {
      "section": "IPC 392",
      "title": "Robbery",
      "confidence": 96,
      "reason": "The complaint indicates forceful theft/snatching."
    }
  ],
  "severity": "medium"
}
```

## 🎨 UI Features

- **Police Theme**: Professional blue and gold color scheme
- **Responsive Design**: Works on all devices
- **Interactive Dashboard**: Real-time statistics and updates
- **Advanced Search**: Multiple filter options
- **Export Capabilities**: CSV/PDF export functionality
- **Loading States**: Smooth user experience with loading indicators

## 🔒 Security Features

- Input validation and sanitization
- Prompt injection prevention
- CORS configuration
- Environment variable protection
- Error handling and logging

## 🧪 Testing

### Run Tests

```bash
pytest tests/
```

### Test Coverage

```bash
pytest --cov=app tests/
```

## 📝 Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GROQ_API_KEY` | Groq API authentication key | Yes |
| `MONGODB_CONNECTION_STRING` | MongoDB connection URI | Yes |
| `DATABASE_NAME` | MongoDB database name | No |
| `GROQ_MODEL` | Groq model to use | No |
| `MAX_RETRIES` | API retry attempts | No |
| `TIMEOUT_SECONDS` | Request timeout | No |

## 🚀 Deployment

### Docker Deployment

```bash
# Build Docker image
docker build -t ipc-bns-ai-system .

# Run container
docker run -p 8000:8000 --env-file .env ipc-bns-ai-system
```

### Cloud Deployment

The application can be deployed on:
- AWS (EC2, Lambda)
- Google Cloud Platform
- Azure
- Heroku
- DigitalOcean

## 🔄 Future Enhancements

1. **Multi-language Support**: Tamil and other regional languages
2. **PDF Upload**: OCR integration for document processing
3. **Audio FIR**: Speech-to-text with Whisper
4. **Similar Case Detection**: Vector similarity search
5. **Advanced Analytics**: Crime pattern analysis
6. **Email Notifications**: Automated alerts for officers
7. **Mobile App**: React Native mobile application
8. **Integration APIs**: Connect with existing police systems

## 🐛 Troubleshooting

### Common Issues

1. **MongoDB Connection Error**
   - Check connection string in `.env`
   - Ensure IP is whitelisted in MongoDB Atlas
   - Verify network connectivity

2. **Groq API Error**
   - Verify API key is correct
   - Check API quota limits
   - Ensure model name is valid

3. **Frontend Not Loading**
   - Check if backend is running
   - Verify static file paths
   - Check browser console for errors

### Logging

Application logs are written to:
- Console (development)
- Log file (production, if configured)

## 📞 Support

For support and questions:
- Create an issue in the repository
- Check the troubleshooting section
- Review API documentation

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Groq for providing the LLM API
- MongoDB for database hosting
- FastAPI for the web framework
- Bootstrap for UI components

---

**Built with ❤️ for law enforcement and legal professionals**
