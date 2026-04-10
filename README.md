# Sentinel X Omega

Production-grade offline AI platform for managing and executing AI models locally.

## Features

- **Offline Operation**: Complete offline AI platform with no cloud dependencies
- **Multi-Model Support**: Vision, Audio, VLM, and LLM models
- **ONNX & TensorFlow Lite**: Ready for optimized model formats
- **SQLite Database**: Lightweight local database for metadata
- **Modular Architecture**: Clean separation of concerns
- **React Frontend**: Modern web interface
- **FastAPI Backend**: High-performance async API
- **Docker Support**: Easy deployment and scaling

## Architecture

```
sentinel_x_omega/
backend/
  app/
    main.py              # FastAPI application entry point
    routes/              # API endpoints
      health.py          # Health check endpoints
      models.py          # Model management endpoints
      agents.py          # Agent management endpoints
    services/            # Business logic
      database_service.py # SQLite database operations
      model_service.py   # Model loading and inference
      agent_service.py   # Agent management and execution
    utils/               # Utilities
      config.py          # Configuration management
      logger.py          # Logging setup
      exceptions.py      # Custom exceptions
  requirements.txt       # Python dependencies

frontend/
  src/
    App.tsx             # Main React application
    components/
      Navbar.tsx        # Navigation component
    pages/
      Dashboard.tsx     # System dashboard
      Models.tsx        # Model management interface
      Agents.tsx        # Agent management interface
      Settings.tsx      # Application settings
  package.json          # Node.js dependencies

models/
  vision/               # Computer vision models
  audio/                # Audio processing models
  vlm/                  # Vision-language models
  llm/                  # Large language models

database/               # SQLite database files

docker/
  Dockerfile            # Backend container
  docker-compose.yml    # Multi-service orchestration
  .env.example          # Environment variables template
```

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- Docker (optional)

### Local Development

1. **Backend Setup**:
```bash
cd backend
pip install -r requirements.txt
python -m app.main
```

2. **Frontend Setup**:
```bash
cd frontend
npm install
npm start
```

3. **Access the Application**:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- API Documentation: http://localhost:8000/docs

### Docker Deployment

1. **Environment Configuration**:
```bash
cd docker
cp .env.example .env
# Edit .env with your configuration
```

2. **Start Services**:
```bash
docker-compose up -d
```

3. **Access the Application**:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000

## API Endpoints

### Health Checks
- `GET /api/v1/health` - Basic health check
- `GET /api/v1/health/detailed` - Detailed system health

### Model Management
- `GET /api/v1/models` - List available models
- `POST /api/v1/models/upload` - Upload new model
- `GET /api/v1/models/{type}/{name}` - Get model info
- `DELETE /api/v1/models/{type}/{name}` - Delete model

### Agent Management
- `GET /api/v1/agents` - List agents
- `POST /api/v1/agents` - Create agent
- `GET /api/v1/agents/{id}` - Get agent info
- `PUT /api/v1/agents/{id}` - Update agent
- `DELETE /api/v1/agents/{id}` - Delete agent
- `POST /api/v1/agents/{id}/execute` - Execute agent

## Supported Model Formats

- **ONNX**: Optimized for inference
- **TensorFlow Lite**: Mobile and edge deployment
- **PyTorch**: Research and development
- **GGUF**: Quantized LLMs

## Configuration

Key environment variables:

```bash
# Database
DATABASE_PATH=database/sentinel_x_omega.db

# Models
MODELS_DIR=models
MAX_LOADED_MODELS=5

# API
API_HOST=0.0.0.0
API_PORT=8000

# Security
SECRET_KEY=your-secret-key-change-in-production

# Performance
MAX_CONCURRENT_EXECUTIONS=3
EXECUTION_TIMEOUT=300
```

## Development

### Adding New Model Types

1. Create model directory in `models/`
2. Update `model_service.py` for new format support
3. Add frontend components as needed

### Extending API

1. Add routes in `backend/app/routes/`
2. Implement business logic in `backend/app/services/`
3. Update frontend components in `frontend/src/pages/`

## Security Notes

- Change default secret key in production
- Enable authentication for sensitive endpoints
- Use HTTPS in production environments
- Regularly update dependencies

## Troubleshooting

### Common Issues

1. **Model Loading Errors**: Check model format compatibility
2. **Database Issues**: Verify file permissions and disk space
3. **Memory Issues**: Adjust `MAX_LOADED_MODELS` setting
4. **Port Conflicts**: Modify port configurations in `.env`

### Logs

Application logs are stored in:
- Backend: `logs/sentinel_x_omega.log`
- Docker: Use `docker-compose logs [service]`

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request

## License

MIT License - see LICENSE file for details.

## Support

For issues and questions:
- Check troubleshooting section
- Review API documentation at `/docs`
- Create GitHub issue for bugs
