# MedSync Clinic Appointment & Telehealth Portal

Client: MedSync Healthcare Group

## Explicit Requirements
- Build a responsive web portal using React and FastAPI for patients, doctors, and clinic admins.
- Patients must register and log in using email/password or Google OAuth, with RBAC permissions separating Patient, Doctor, and Admin views.
- Patients must be able to book, reschedule, and cancel 30-minute video or in-clinic appointments.
- Store patient appointment records in PostgreSQL and send email reminders 24 hours before appointments via SendGrid.
- Admins need a monthly appointment summary exported as CSV and PDF.

## Notes & Open Points
- The UI should feel modern, clean, and user-friendly.
- We might also want Stripe online payments and SMS reminders eventually if possible.
- Target MVP launch is in 10 weeks with a budget of $18,000, hosted on AWS.
