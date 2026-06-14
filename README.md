Domino's Management Excel Suite (DMES)
An early Python/Kivy proof-of-concept exploring role-based restaurant management using Google Sheets and the Google Sheets API.
Originally built to demonstrate how multiple operational systems could be unified into a single desktop application, DMES became the foundation that eventually evolved into the CrewPulse project.

📌 Project Status
Current Version: Prototype
Status: Archived Prototype (Public Showcase)

💡 Project Overview
DMES was designed as a proof-of-concept for a modular management platform that would eventually integrate with multiple Google Sheets and Google Apps Script systems.
The long-term vision was for each operational system to maintain its own spreadsheet and Apps Script backend while communicating through a central management application. Employee permissions, available features, and data visibility would all be determined by each user's assigned role.
While those integrations were planned, this public prototype currently connects only to its own Google Sheets database through the Google Sheets API.
The project demonstrates the architecture, user interface, and development approach that would later evolve into CrewPulse.

🚀 Core Capabilities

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
Games and engagement prototype
Animated Kivy desktop interface


🛠 Built With

Python
Kivy
Google Sheets API
Google Drive API
gspread
OAuth2


💡 Why I Built This
At the time, I wanted to demonstrate to my employer what could be accomplished by building custom internal software instead of relying entirely on third-party applications.
The goal was never simply to recreate existing software.
The goal was to build a modular platform capable of handling employee management, scheduling, communication, attendance, training, reporting, and operational tools from a single application.
Although this version never expanded beyond its own Google Sheets backend, it proved the concept was achievable and ultimately inspired the creation of CrewPulse.

⚙ Key Features

Role-based user permissions
Google Sheets database
Employee authentication
Account creation workflow
Store-specific employee records
Weekly availability editor
Dashboard interface
Animated transitions
Modular panel architecture
Foundation for future expansion


🧱 Planned Architecture
The original vision consisted of multiple independent Google Sheets systems, each responsible for a different operational area.
Examples included:

Employee Availability
Scheduling
Attendance
Messaging
Training
Reporting
Task Management
Performance Tracking

Each system would maintain its own Apps Script backend while sharing information through the central DMES application.
Although this architecture was never fully implemented, it directly influenced the design philosophy later used in CrewPulse.

📸 Screenshots
Login Screen
Employee authentication with store selection.

Dashboard
Role-based dashboard displaying available management tools.

Employee Availability
Weekly availability editor synchronized with Google Sheets.

Task Management
Prototype task management interface.

Messaging
Internal communication prototype.

Profile Management
Employee profile management with Google Drive image support.

📜 Development Notes
This repository is intentionally preserved as an early prototype.
It represents an important milestone in my software development journey and demonstrates how my application architecture evolved over time.
Rather than continuing development of DMES, I chose to redesign the project from the ground up into what eventually became CrewPulse, incorporating lessons learned from this prototype.

⚠ Notes

This project is a prototype and is not considered production software.
The public version connects only to its own Google Sheets database.
Planned integrations with additional Google Apps Script systems were never completed.
Credentials and sensitive configuration have been removed from the public repository.


📫 Contact
📧 michael.e.freese.tech@gmail.com
Open to feedback, collaboration, and software development opportunities.
