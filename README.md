# University Stakeholder Rating System

A Django-based survey and analytics platform for Zimbabwean university trade fairs and agricultural shows.

## Features
- **Survey UI**: Mobile-friendly stakeholder rating surveys with star ratings, Likert scales, and open text
- **Stakeholder Types**: Alumni, Business, Industry, Community, Government
- **Admin Dashboard**: Real-time analytics with charts (Chart.js), NPS scores, satisfaction indices
- **Multi-Event Support**: Manage multiple trade fairs / agricultural shows
- **Export**: CSV/Excel export of results

## Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate        # Linux/Mac
venv\Scripts\activate           # Windows

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply migrations
python manage.py migrate

# 4. Create superuser
python manage.py createsuperuser

# 5. Load sample data (optional)
python manage.py loaddata sample_data.json

# 6. Run server
python manage.py runserver
```

## URLs
- `/` → Survey landing page (stakeholder selects event & begins survey)
- `/survey/<event_slug>/` → Survey form
- `/survey/thankyou/` → Submission confirmation
- `/dashboard/` → Admin analytics dashboard (login required)
- `/admin/` → Django admin panel

## Project Structure
```
uni_rating/
├── manage.py
├── requirements.txt
├── uni_rating/           # Project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── surveys/              # Main app
│   ├── models.py         # Event, Question, Response, Answer
│   ├── views.py          # Survey flow + Dashboard
│   ├── forms.py          # Dynamic survey form
│   ├── urls.py
│   ├── admin.py
│   └── analytics.py      # Aggregation & index calculations
├── templates/
│   ├── base.html
│   ├── surveys/
│   │   ├── landing.html
│   │   ├── survey.html
│   │   └── thankyou.html
│   └── dashboard/
│       └── dashboard.html
└── static/
    ├── css/style.css
    └── js/dashboard.js
```
