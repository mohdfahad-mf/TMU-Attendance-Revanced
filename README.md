# TMU Attendance Revanced

## Description

This project is a web application designed to scrape, display, and analyze student attendance data from the Teerthanker Mahaveer University (TMU) student portal. It provides a modern, user-friendly interface to view overall attendance, detailed daily status, and includes a handy attendance calculator to help students manage their attendance effectively.

## Features

-   **Secure Student Login:** Authenticates through the official TMU student portal.
-   **Automated Data Scraping:** Fetches the latest semester's attendance data automatically after login.
-   **Comprehensive Attendance Dashboard:**
    -   Displays a summary of all courses with Present, Absent, and Total classes.
    -   Color-coded percentage indicators for quick assessment:
        -   **Green (>= 75%):** Safe
        -   **Yellow (>= 60%):** Warning
        -   **Red (< 60%):** Danger Zone
-   **Detailed Attendance View:**
    -   Click on any course's "Total", "Present", or "Absent" count to see a detailed, day-by-day attendance record in a modal view.
    -   The detailed view includes date, day of the week, lecture hour, status (Present/Absent), and the faculty member who marked the attendance.
-   **Interactive Attendance Calculator:**
    -   Click on a course name or percentage to open the calculator.
    -   Dynamically calculate how many more classes you can miss or need to attend to achieve a target percentage (e.g., 60%, 65%, 70%, 75%).
    -   Adjust present or absent counts to see the immediate impact on your percentage.
-   **Modern & Responsive UI:** The interface is designed to be intuitive and works seamlessly on both desktop and mobile devices.

## Technologies Used

-   **Backend:** Python, FastAPI, Uvicorn
-   **Web Scraping:** Selenium, Beautiful Soup 4
-   **Database:** SQLite
-   **Frontend:** HTML5, CSS3, JavaScript
-   **Web Driver:** Mozilla GeckoDriver

## Setup and Installation

1.  **Clone the repository:**
    ```bash
    git clone <repository-url>
    cd "V15 (Copy)"
    ```

2.  **Install Python dependencies:**
    Make sure you have Python 3 installed. Then, run the following command to install the required packages:
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: A `requirements.txt` file is not provided, but you can create one with the following content or install packages manually.)*
    ```
    fastapi
    uvicorn
    selenium
    beautifulsoup4
    Jinja2
    ```

3.  **Download GeckoDriver:**
    Download the latest version of `geckodriver` for your operating system from the official [Mozilla GeckoDriver releases page](https://github.com/mozilla/geckodriver/releases). Extract the executable.

4.  **Configure GeckoDriver Path:**
    The application expects the `geckodriver` executable to be available in your system's PATH or specified via the `GECKODRIVER_PATH` environment variable.
    You can set the environment variable like this (replace `/path/to/your/geckodriver` with the actual path):
    ```bash
    export GECKODRIVER_PATH="/path/to/your/geckodriver"
    ```
    Alternatively, place the `geckodriver` executable in a directory that is already in your system's PATH (e.g., `/usr/local/bin`).

## Usage

1.  **Run the application:**
    Execute the following command in your terminal from the project's root directory:
    ```bash
    uvicorn main:app --reload
    ```

2.  **Access the application:**
    Open your web browser and navigate to `http://127.0.0.1:8000`.

3.  **Login:**
    Enter your TMU portal enrollment number and password. The login process involves scraping the portal and may take 10-15 seconds.

4.  **View Attendance:**
    After a successful login, you will be redirected to the attendance dashboard where you can view and interact with your data.

## File Descriptions

-   `main.py`: The core FastAPI application. It handles routing, web scraping logic, database interactions, and serves the HTML templates.
-   `templates/login.html`: The HTML template for the user login page.
-   `templates/attendance.html`: The main HTML template that displays the attendance dashboard, detailed view modals, and the attendance calculator.
-   `attendance.db`: An SQLite database that stores the summarized attendance data for each course.
-   `detailed_attendance.db`: An SQLite database that stores the detailed, day-wise attendance records for every course.
-   `credentials.db`: An SQLite database used to cache the user's login credentials.
