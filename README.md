# Chhatravani

### Nationwide Smart Campus Grievance & Institutional Intelligence System

![Python](https://img.shields.io/badge/Python-3.13-blue)
![Flask](https://img.shields.io/badge/Flask-Backend-black)
![Database](https://img.shields.io/badge/Database-TiDB-orange)
![ML](https://img.shields.io/badge/ML-Scikit--learn-green)
![Deployment](https://img.shields.io/badge/Deployment-Live-brightgreen)

**[Live Application](https://chhatravani.onrender.com/)**

## Overview

Chhatravani is a nationwide full-stack campus grievance management
and institutional intelligence platform designed to improve student
welfare, institutional transparency, administrative accountability,
and data-driven decision-making across Indian higher education.

The platform connects students, institutional management, higher
authorities, and platform administrators through a structured
digital grievance resolution ecosystem.

## Project Highlights

| Metric | Achievement |
|---|---|
| Official institution directory | 70,542 institutions |
| Geographic coverage | 36 Indian States and UTs |
| User portals | 4 role-based portals |
| Machine learning | Complaint classification and similarity detection |
| Deployment | Live cloud-hosted application |
| Data source | Official AISHE directory via AIKosh |

## Key Features

### Student Portal

- Secure registration and authentication
- Searchable nationwide institution directory
- Public, private, and anonymous complaints
- Complaint evidence submission
- Community complaint support
- Complaint status tracking
- AI-assisted complaint categorization
- Similar complaint detection
- Resolution confirmation and reopening
- Complaint escalation

### Institutional Management Portal

- Institution-specific complaint dashboard
- Structured grievance resolution workflow
- Official responses and resolution evidence
- Complaint activity history
- Institutional performance analytics
- Administrative accountability indicators

### Higher Authority Portal

- Escalated grievance monitoring
- Institutional accountability analysis
- Resolution deadline management
- Escalation tracking

### Platform Administration

- Restricted administrative access
- Institution verification and management
- Management account approval
- Account administration
- Administrative audit records
- Multi-factor authentication and CAPTCHA protection

## Machine Learning and Data Intelligence

Chhatravani integrates machine learning and statistical analytics
to assist grievance management.

- Natural Language Processing
- TF-IDF text vectorization
- Logistic Regression classification
- Cosine similarity-based complaint detection
- Urgency keyword detection
- Institutional performance analytics
- Response and resolution time analysis
- Data-driven accountability indicators

Machine learning suggestions assist users rather than replace
human administrative decisions.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | HTML5, CSS3, JavaScript, Bootstrap |
| Backend | Python, Flask |
| Database | MySQL, TiDB Cloud |
| ORM | SQLAlchemy |
| Database migrations | Flask-Migrate, Alembic |
| Machine learning | Scikit-learn |
| Data analytics | Pandas, NumPy |
| Visualization | Chart.js |
| File processing | Pillow, OpenPyXL |
| Cloud storage | Supabase |
| Hosting | Render |
| Version control | Git, GitHub |

## System Architecture

```mermaid
flowchart TD
    S[Students] --> A[Flask Application]
    M[Institutional Management] --> A
    H[Higher Authorities] --> A
    O[Platform Administrator] --> A
    A --> B[Authentication and Authorization]
    A --> C[Complaint Workflow Engine]
    A --> D[Machine Learning Engine]
    A --> E[Analytics Engine]
    A --> F[Institution Directory]
    B --> G[(TiDB Cloud)]
    C --> G
    E --> G
    F --> G
    C --> I[Private Supabase Storage]
```

## Security Implementation

- Role-based access control
- Institution-level data isolation
- Password hashing
- CSRF protection
- Login rate limiting
- Session revocation
- Multi-factor administrative authentication
- CAPTCHA verification
- TLS database connections
- Private evidence storage
- File upload validation
- Administrative audit logging
- Encrypted database backups
- Environment-based secret management

Production credentials, personal information, complaint evidence,
and database backups are not distributed with the public repository.

## Nationwide Institution Directory

The platform integrates 70,542 official higher education
institution records sourced from AISHE datasets published
through AIKosh.

Directory capabilities include:

- Institution name and AISHE code search
- State and district filtering
- Automatic institution information retrieval
- College, university, and standalone institution support
- Manual institution submission and verification

Directory inclusion does not imply institutional endorsement,
partnership, or verified management participation.

## Project Status

The core application is implemented and deployed.

The current deployment supports controlled use and demonstration.
Large-scale concurrent-user capacity and comprehensive penetration
testing remain future validation activities.

## Future Scope

- Advanced predictive grievance analytics
- Regional authority jurisdiction mapping
- Automated operational monitoring
- Large-scale performance optimization
- Multilingual accessibility
- Expanded institutional participation
- Mobile application integration

## Developer

**Sourabh**

Interests: Full-Stack Development, Python, Machine Learning,
Data Analytics, Database Systems, and Cloud Computing.

**GitHub:** [s0urabh0703](https://github.com/s0urabh0703)

## Data Attribution

Institution directory data is sourced from official AISHE
datasets published through AIKosh by the Ministry of Education,
Department of Higher Education, Government of India.

The datasets are published under the Government Open Data
License - India, subject to applicable terms.

Chhatravani is an independent project and does not claim
government affiliation or endorsement.

---

**Chhatravani - Empowering Student Voices Through Technology.**
