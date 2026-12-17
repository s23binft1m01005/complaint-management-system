# Assistant Complaint Management System (ACMS)

**A Web-Based Complaint Management System developed using Python Flask and SQLite.**

[Live Website](https://s23binft1m01005.pythonanywhere.com/) | [GitHub Repository](https://github.com/s23binft1m01005/complaint-management-system)

## 1. Project Overview

The Assistant Complaint Management System (ACMS) is a web-based application designed to make complaint submission, tracking, and management easier and more organized.

The system provides a centralized platform where users can create accounts, log in, submit complaints, and monitor their complaint status. Administrators can manage submitted complaints and update their progress.

## 2. Project Objectives

- Provide an organized platform for submitting complaints.
- Enable users to track complaint progress.
- Help administrators manage complaints efficiently.
- Maintain user and complaint records in a database.
- Improve transparency in the complaint-handling process.

## 3. Main Features

### User Module
- User registration and login.
- User dashboard.
- Complaint submission.
- Complaint categorization.
- Complaint priority selection.
- Complaint status tracking.

### Administrator Module
- Administrator account and login.
- Administrator dashboard.
- View and manage submitted complaints.
- Update complaint priorities.
- Update complaint statuses.
- Monitor complaint records.

## 4. Complaint Categories

The system includes the following categories:

- Academic
- Administration
- Facilities
- IT Support
- Finance
- Student Services
- Other

## 5. Complaint Priorities and Statuses

**Priorities:**
- Low
- Medium
- High

**Statuses:**
- Pending
- In Progress
- Resolved

## 6. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML5 | Webpage structure |
| CSS3 | Website styling |
| Bootstrap | Responsive interface |
| JavaScript | Frontend interactions |
| SQLite | Database management |
| GitHub | Source code management |
| PythonAnywhere | Web hosting |

## 7. Project Structure

```text
complaint-management-system/
│
├── static/
├── templates/
├── app.py
├── requirements.txt
├── README.md
├── SDD.docx
└── SRS Complaint Management System.docx
```

## 8. Installation and Execution

To run the project on a local computer:

**Step 1: Clone the repository**

```bash
git clone https://github.com/s23binft1m01005/complaint-management-system.git
```

**Step 2: Open the project folder**

```bash
cd complaint-management-system
```

**Step 3: Install dependencies**

```bash
pip install -r requirements.txt
```

**Step 4: Run the application**

```bash
python app.py
```

**Step 5: Open the application in a browser**

```text
http://127.0.0.1:5000
```

## 9. Database

ACMS uses SQLite for storing application data, including user accounts and complaint records.

The application initializes its database through its Flask application code.

## 10. Live Deployment

The application is deployed using PythonAnywhere.

**Live Website:**  
https://s23binft1m01005.pythonanywhere.com/

The hosted application can be accessed through a web browser using the link above.

## 11. Project Documentation

The repository also contains the following project documents:

- Software Requirements Specification (SRS)
- Software Design Document (SDD)

## 12. Author

**Ahmad Khan**

**Project Title:** Assistant Complaint Management System (ACMS)  
**Academic Level:** BS Information Technology  
**Project Type:** Final Year Project

---

*Developed for academic and educational purposes.*
