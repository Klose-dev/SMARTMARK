# SMARTMARK

SMARTMARK is an advanced face recognition based attendance system designed for company employees. It streamlines attendance tracking, enhances security, and reduces manual errors by automatically recording employee presence using facial identification.

---

## Version Overview

### V1 — Current Implementation (Production Ready)

**Core Attendance Engine**
- Face detection via MTCNN (PyTorch)
- Face recognition via FaceNet (InceptionResnetV1, VGGFace2 pretrained)
- 128-dimensional embedding extraction and cosine similarity matching
- Configurable confidence thresholds
- Real-time webcam check-in/check-out with auto-mark capability
- CCTV camera integration (RTSP, HTTP/MJPEG, USB, IP cameras)
- Multi-camera management with per-camera recognition intervals

**Employee Management**
- Employee profiles with department, designation, contact info
- Department hierarchy and organization
- Profile images and custom employee IDs
- Active/inactive status tracking

**Attendance Tracking**
- Daily attendance records with check-in/check-out times
- Status classification: Present, Late, Absent, Half Day, On Leave
- Confidence scoring per attendance event
- Detailed audit logs (AttendanceLog) with timestamps and confidence
- Minimum gap enforcement between check-in and check-out
- Configurable check-in/check-out time windows
- Manual override capability with audit trail

**Reporting System**
- Daily attendance reports
- Monthly attendance reports
- Employee-specific reports
- Department-level reports
- Dashboard with real-time statistics
- Export capabilities (CSV/Excel via SavedReport model)

**System Configuration**
- Global system settings (time windows, thresholds)
- Data type validation (string, integer, float, boolean, time)
- Admin audit logging for all administrative actions

**Security Features Implemented**
- Face embedding encryption at rest (AES-GCM)
- Biometric consent tracking and withdrawal workflow
- Configurable data retention with automated deletion
- CCTV credentials stored via secrets manager reference
- CSRF protection on all state-changing endpoints
- Rate limiting on recognition endpoints
- Audit logging for all sensitive operations
- Role-based access control
- Secure password handling (Django auth)
- HTTPS enforcement in production
- Environment-based configuration management

---

### V2 — Planned Enhancements (Roadmap)

**Trust & Intelligence Layer**
- Liveness detection and anti-spoofing (MiniFASNet/Silent-Face-Anti-Spoofing ONNX)
- Composite Trust Score engine (liveness + confidence + context + history)
- AI-powered anomaly detection (rule engine + Isolation Forest)
- Explainable alerts with SHAP values for ML decisions
- Human-in-the-loop review queue for low-trust events

**Employee Self-Service (Mobile PWA)**
- Installable Progressive Web App with offline support
- Mobile check-in with camera access and liveness challenges
- Attendance history with correction requests
- Leave request workflow (employee → manager → auto-mark)
- Shift calendar view with swap requests
- Push notifications (Web Push/VAPID)
- Geofence validation for mobile check-ins
- WebAuthn biometric unlock (FaceID/TouchID/Windows Hello)

**Shift, Site & Hybrid Intelligence**
- Shift definitions, templates, and rotating rosters
- Per-employee shift assignments with grace periods
- Multi-site support with camera-to-site mapping
- Geofence zones (polygon/circle) per site
- Approved remote/hybrid work days with IP/VPN validation
- Shift swap and cover request workflows

**Privacy-First Biometric Controls**
- Encrypted embeddings with key rotation (HashiCorp Vault/AWS KMS)
- Versioned biometric consent records with withdrawal
- Automated retention enforcement and scheduled deletion
- GDPR Article 20 data export (JSON/ZIP)
- GDPR Article 17 right to erasure (one-click purge)
- CCTV credentials fully externalized to secrets manager

**Edge CCTV Agent (Offline-First)**
- Local inference agent (Python/Go) for Jetson/RPi/x86
- ONNX Runtime/TensorRT optimized models
- SQLite event queue with signed JWT batch sync
- Camera health monitoring (heartbeat, frame rate, latency)
- Fleet management UI with OTA model updates
- Survives extended network outages

**Integration Framework**
- Webhook system with retry, backoff, dead-letter queue
- Payroll connectors (generic CSV/API + ADP/local adapters)
- HRIS connectors (BambooHR, Workday, ADP)
- Scheduled report delivery (email, S3, SharePoint, Slack/Teams)
- Access control system API (HID, Honeywell, Paxton)
- Real-time notifications via Slack/Teams/email

**Platform & Observability**
- Versioned REST API (DRF) with OpenAPI/Swagger docs
- JWT authentication with refresh rotation
- Real-time updates via SSE/Django Channels
- Comprehensive test suite (unit, integration, contract)
- CI/CD pipeline (lint, test, build, deploy)
- Structured logging, Prometheus metrics, Sentry integration
- Health endpoints for orchestration

---

## Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Mobile PWA    │     │  Web Dashboard  │     │  CCTV Cameras   │
│  (Employee)     │     │  (HR/Admin)     │     │  (RTSP/HTTP)    │
└────────┬────────┘     └────────┬────────┘     └────────┬────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │      Django Backend      │
                    │  ┌───────────────────┐  │
                    │  │  REST API (DRF)   │  │
                    │  │  Web Views        │  │
                    │  │  WebSocket/SSE    │  │
                    │  └───────────────────┘  │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │   Face Recognition Svc  │
                    │  • MTCNN (detection)    │
                    │  • FaceNet (embedding)  │
                    │  • MiniFASNet (liveness)│
                    │  • Trust Score Engine   │
                    │  • Anomaly Detection    │
                    └────────────┬────────────┘
                                 │
                    ┌────────────▼────────────┐
                    │      PostgreSQL DB      │
                    │  • Encrypted embeddings │
                    │  • Audit logs           │
                    │  • Attendance records   │
                    └─────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Django 5.2, Python 3.11+ |
| Face Recognition | PyTorch, facenet-pytorch, MTCNN, InceptionResnetV1 |
| Anti-Spoofing (V2) | ONNX Runtime, MiniFASNet / Silent-Face-Anti-Spoofing |
| ML Anomaly (V2) | scikit-learn (Isolation Forest), XGBoost, SHAP |
| Database | PostgreSQL (psycopg2) |
| API | Django REST Framework, SimpleJWT |
| Frontend | Django Templates, Bootstrap 5, HTMX/Alpine.js (PWA) |
| Caching/Queue | Redis (Celery for async tasks) |
| Monitoring | Prometheus, Sentry, Structured Logging |
| Deployment | Docker, Docker Compose, GitHub Actions |

---

## Quick Start

```bash
# Clone and setup
git clone https://github.com/Klose-dev/SMARTMARK.git
cd SMARTMARK

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your settings

# Database setup
python manage.py migrate
python manage.py createsuperuser

# Collect static files
python manage.py collectstatic

# Run development server
python manage.py runserver
```

**Environment Variables** (see `.env.example`):
- `SECRET_KEY` — Django secret key
- `DEBUG` — Debug mode (False in production)
- `DATABASE_URL` — PostgreSQL connection string
- `FACE_RECOGNITION_THRESHOLD` — Cosine similarity threshold (default: 0.6)
- `FACE_CONFIDENCE_THRESHOLD` — Minimum confidence for auto-mark (default: 0.7)
- `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` — Web Push keys (V2)

---

## Project Structure

```
SMARTMARK/
├── attendance/           # Attendance tracking, CCTV, settings
├── employees/            # Employee and department management
├── face_recognition_app/ # Face detection, recognition, liveness
├── reports/              # Reporting engine
├── accounts/             # Authentication, audit logging
├── landing/              # Public landing page
├── api/                  # REST API (V2)
├── integrations/         # Webhook framework, connectors (V2)
├── edge_agent/           # CCTV edge agent (V2)
├── templates/            # Django templates
├── static/               # Static assets
├── media/                # Uploaded files (face images, logs)
├── requirements.txt      # Python dependencies
├── manage.py             # Django management script
└── .env                  # Environment configuration (not in repo)
```

---

## Security Summary

The following security measures are implemented (details in private documentation):

- Biometric data encryption at rest with rotating keys
- Consent management with granular withdrawal
- Automated data retention and deletion policies
- Secrets management for all external credentials
- Secure authentication and session management
- Comprehensive audit logging
- Network and transport security
- Input validation and sanitization
- Rate limiting and abuse prevention
- Regular security testing procedures

> **Note:** Detailed security implementation documentation is maintained separately and not published in this repository.

---

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## License

Proprietary — All rights reserved.

---

## Support

For technical inquiries or security concerns, contact the development team.