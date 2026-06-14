# Domino's Management Excel Suite (DMES)

An early Python/Kivy proof-of-concept exploring role-based restaurant management using Google Sheets and the Google Sheets API.
Originally built to demonstrate how multiple operational systems could be unified into a single desktop application, DMES became the foundation that eventually evolved into the CrewPulse project.

---

## 📌 Project Status
Current Version: Prototype
Status: Archived Prototype (Public Showcase)

---

## 💡 Project Overview
DMES was designed as a proof-of-concept for a modular management platform that would eventually integrate with multiple Google Sheets and Google Apps Script systems.
The long-term vision was for each operational system to maintain its own spreadsheet and Apps Script backend while communicating through a central management application. Employee permissions, available features, and data visibility would be determined by each user's assigned role.
While those integrations were planned, this public prototype currently connects only to its own Google Sheets database through the Google Sheets API.
The project demonstrates the architecture, user interface, and development approach that would later evolve into CrewPulse.

---

## 🔧 Core Capabilities

Secure employee login
Employee account creation
Role-based permissions
Google Sheets database integration
Store selection
Employee availability management
Task management prototype
Internal messaging prototype
Attendance tracking prototype
Code generation system
Games and employee engagement prototype
Animated Kivy desktop interface

---

## 🛠️ Built With

- Python
- Kivy
- Google Sheets API
- Google Drive API
- gspread
- OAuth2

---

## 💡 Why I Built This
I originally built DMES to demonstrate to my employer what could be accomplished through custom internal software rather than relying entirely on third-party applications.
The goal was never simply to recreate existing software. The vision was to build a centralized management platform capable of handling employee management, scheduling, attendance, messaging, reporting, training, and operational tools from a single application.
Although this version never expanded beyond its own Google Sheets backend, it successfully proved the concept and ultimately became the architectural foundation for CrewPulse.

---

## ⚙️ Key Features

- Role-based access control
- Google Sheets database integration
- Employee authentication
- Employee account creation
- Store-specific employee records
- Weekly availability management
- Dashboard interface
- Animated desktop UI
- Modular panel architecture
- Expandable framework for future systems

---

## 🏗️ Planned Architecture
The original vision consisted of multiple independent Google Sheets systems, each responsible for a different operational area while sharing information through a central application.
Planned modules included:

- Employee Availability
- Scheduling
- Attendance Tracking
- Internal Messaging
- Employee Training
- Operational Reporting
- Task Management
- Performance Tracking

Although these integrations were never completed, the modular architecture directly influenced the design philosophy later used to build CrewPulse.

---

## 🚀 How It Works

1. Employee selects their store.
2. User logs in or creates a new account.
3. Permissions are assigned based on employee role.
4. Dashboard displays role-specific tools.
5. Employee data is synchronized through Google Sheets.
6. Individual management modules provide access to operational features.

---
## 📸 Screenshots

---

Login Screen
Employee authentication with store selection.

---

Dashboard
Role-based dashboard displaying available management tools.

---

Employee Availability
Weekly availability editor synchronized with Google Sheets.

---

Task Management
Prototype task management interface.

---

Messaging
Internal communication prototype.

---

Profile Management
Employee profile management with Google Drive image support.

---

## 📜 Version History
Prototype Release — 2026

---

Initial public GitHub release
Python/Kivy desktop application
Google Sheets database integration
Role-based authentication
Employee account creation
Dashboard interface
Availability management
Foundation for the future CrewPulse platform

---

## ⚠️ Notes

This repository is an archived prototype and is not considered production software.
The public version connects only to its own Google Sheets database through the Google Sheets API.
Planned integrations with additional Google Apps Script systems were never completed.
Credentials, API secrets, and sensitive configuration files have been removed from the public repository.

---

## 📫 Contact

📧 [Email Me](mailto:michael.e.freese.tech@gmail.com)

Open to feedback, collaboration, and software development opportunities.
