from fastapi import FastAPI, Request, Form, HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from fastapi.templating import Jinja2Templates
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.service import Service
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support.ui import Select
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup
import sqlite3
import re
import uvicorn
import os
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()
templates = Jinja2Templates(directory="templates")

def wait_for_element(driver, by, value, timeout=10):
    wait = WebDriverWait(driver, timeout)
    return wait.until(EC.element_to_be_clickable((by, value)))

def sanitize_table_name(name):
    sanitized = re.sub(r'[^\w\s]', '', name)
    sanitized = re.sub(r'\s+', '_', sanitized.strip())
    return f"{sanitized.lower()}"

def navigate_to_attendance_summary(driver):
    """Navigates to the attendance summary page and selects the latest semester."""
    driver.get("http://portal3.tmu.ac.in/Student/ViewAttendance.aspx")

    # Wait for dropdown to be present
    wait = WebDriverWait(driver, 10)
    dropdown = wait.until(EC.presence_of_element_located((By.ID, "ContentPlaceHolder1_ddlSem")))

    # Get and select the later semester value
    select = Select(dropdown)
    options = [opt.get_attribute('value') for opt in select.options]

    # Roman numeral values and their decimal equivalents
    roman_to_decimal = {
        'I': 1, 'II': 2, 'III': 3, 'IV': 4,
        'V': 5, 'VI': 6, 'VII': 7, 'VIII': 8
    }

    # Safely convert options to decimal values with error handling
    decimal_values = []
    for opt in options:
        if opt in roman_to_decimal:
            decimal_values.append(roman_to_decimal[opt])
        else:
            print(f"Warning: Unexpected semester value: {opt}")
            decimal_values.append(0)  # Default value for unknown roman numerals

    # Find the higher value with error checking
    if decimal_values:
        max_value = max(decimal_values)
        max_value_index = decimal_values.index(max_value)

        # Select the option with higher value
        if max_value_index < len(options):  # Additional safety check
            select.select_by_value(options[max_value_index])
    else:
        print("Warning: No semester options found")

    # Click the search button
    wait_for_element(driver, By.ID, "ContentPlaceHolder1_btnSearch").click()
    driver.implicitly_wait(10)
    wait_for_element(driver, By.ID, "ContentPlaceHolder1_btnSearch").click()
    driver.implicitly_wait(10)

def get_user_info_and_attendance(driver, return_type="both"):
    try:
        # Navigate and select semester first
        navigate_to_attendance_summary(driver)
        
        html_source = driver.page_source
        soup = BeautifulSoup(html_source, 'html.parser')

        name_tag = soup.find("span", {"id": "lblName"})
        user_name = name_tag.text.strip() if name_tag else "Unknown"

        if return_type in ["both", "attendance"]:
            data = []
            i = 0
            while True:
                row = [i + 1]
                course = soup.find(id=f'ContentPlaceHolder1_grdAttendanceReport_lblCourse_{i}')

                if not course:
                    break

                present = soup.find(id=f'ContentPlaceHolder1_grdAttendanceReport_lbllecture_{i}')
                total = soup.find(id=f'ContentPlaceHolder1_grdAttendanceReport_lblDel_{i}')
                percentage = soup.find(id=f'ContentPlaceHolder1_grdAttendanceReport_lblPer_{i}')

                present_val = int(present.text.strip()) if present else 0
                total_val = int(total.text.strip()) if total else 0
                absent_val = total_val - present_val

                row.extend([
                    course.text.strip(),
                    present_val,
                    absent_val,
                    total_val,
                    percentage.text.strip() if percentage else 'N/A'
                ])
                data.append(row)
                i += 1

        if return_type == "user_info":
            return user_name
        elif return_type == "attendance":
            return data
        else:
            return user_name, data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Wrong enrollment no. or password please Enter Correct details")

def setup_firefox_driver(geckodriver_path):
    firefox_options = Options()
    firefox_options.add_argument("--headless")
    firefox_options.add_argument("--width=1920")
    firefox_options.add_argument("--height=1080")
    firefox_options.set_preference("permissions.default.image", 2)
    firefox_options.set_preference("webdriver.load.strategy", "eager")
    firefox_options.set_preference("extensions.enabledScopes", 0)

    service = Service(geckodriver_path)
    driver = webdriver.Firefox(service=service, options=firefox_options)
    return driver

def login_to_portal(driver, enrollment_number, password):
    driver.get("https://portal3.tmu.ac.in/")
    userid_field = wait_for_element(driver, By.ID, "txtUserid")
    userid_field.send_keys(enrollment_number)

    password_field = wait_for_element(driver, By.ID, "txtpassword")
    password_field.send_keys(password)

    login_button = wait_for_element(driver, By.ID, "ImgBttn_Login")
    login_button.click()

    try:
        # Wait for an element that should appear after a successful login.
        WebDriverWait(driver, 5).until(EC.presence_of_element_located((By.ID, "lblName")))
    except TimeoutException:
        # If the element doesn't appear in time, login likely failed.
        raise HTTPException(status_code=401, detail="Invalid enrollment number or password.")
    
def scrape_detailed_attendance(driver, course_name, view_button_id):
    table_name = sanitize_table_name(course_name)

    view_button = wait_for_element(driver, By.ID, view_button_id)
    driver.execute_script("arguments[0].click();", view_button)

    wait_for_element(driver, By.ID, 'ContentPlaceHolder1_grdAttandanceDetails')

    soup = BeautifulSoup(driver.page_source, 'html.parser')
    table = soup.find('table', id='ContentPlaceHolder1_grdAttandanceDetails')

    attendance_data = []
    if table:
        for row in table.find_all('tr')[1:]:
            columns = row.find_all('td')
            if len(columns) >= 6:
                attendance_data.append((
                    columns[0].text.strip(),
                    columns[1].text.strip(),
                    columns[2].text.strip(),
                    columns[3].text.strip(),
                    columns[4].text.strip(),
                ))

    return attendance_data

def init_detailed_db():
    connection = sqlite3.connect("detailed_attendance.db")
    cursor = connection.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = cursor.fetchall()

    for table in tables:
        cursor.execute(f"DROP TABLE IF EXISTS {table[0]}")

    connection.commit()
    cursor.close()
    connection.close()

def save_detailed_attendance(course_name, attendance_data):
    connection = sqlite3.connect("detailed_attendance.db")
    cursor = connection.cursor()

    table_name = sanitize_table_name(course_name)

    cursor.execute(f'''
    CREATE TABLE IF NOT EXISTS "{table_name}" (
        sl_no INTEGER,
        lecture_date TEXT,
        hour INTEGER,
        attendance_status TEXT,
        marked_by TEXT,
        UNIQUE(sl_no, lecture_date, hour)
    )
    ''')

    cursor.executemany(f'''
    INSERT OR REPLACE INTO "{table_name}"
    (sl_no, lecture_date, hour, attendance_status, marked_by)
    VALUES (?, ?, ?, ?, ?)
    ''', attendance_data)

    connection.commit()
    cursor.close()
    connection.close()

def connect_to_sqlite():
    connection = sqlite3.connect("attendance.db")
    return connection

def init_db():
    connection = connect_to_sqlite()
    cursor = connection.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS attendance_table (
        sr_no INTEGER PRIMARY KEY,
        course TEXT,
        present INTEGER,
        absent INTEGER,
        total INTEGER,
        percentage TEXT
    )
    """)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_info (
        id INTEGER PRIMARY KEY,
        name TEXT
    )
    """)

    connection.commit()
    cursor.close()
    connection.close()

def save_user_info(user_name):
    connection = connect_to_sqlite()
    cursor = connection.cursor()
    cursor.execute("INSERT OR REPLACE INTO user_info (id, name) VALUES (1, ?)", (user_name,))
    connection.commit()
    cursor.close()
    connection.close()

def save_to_sqlite(data):
    connection = connect_to_sqlite()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM attendance_table")
    insert_query = """
    INSERT INTO attendance_table (sr_no, course, present, absent, total, percentage)
    VALUES (?, ?, ?, ?, ?, ?)
    """
    for row in data:
        cursor.execute(insert_query, row)
    connection.commit()
    cursor.close()
    connection.close()

@app.get("/", response_class=HTMLResponse)
async def login_form(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

@app.post("/login")
async def login(request: Request, username: str = Form(...), password: str = Form(...)):
    driver = None
    try:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        # Default to the bundled geckodriver, good for local execution
        geckodriver_path = os.path.join(script_dir, "browser_driver", "geckodriver")
        
        # Allow overriding with an environment variable, good for Docker
        geckodriver_path = os.getenv("GECKODRIVER_PATH", geckodriver_path)
        driver = setup_firefox_driver(geckodriver_path)
        
        login_to_portal(driver, username, password)

        init_detailed_db()

        # First, get the summary data and save it
        user_name, attendance_data = get_user_info_and_attendance(driver)
        save_user_info(user_name)
        save_to_sqlite(attendance_data)

        # Now, loop to get detailed data, re-navigating each time
        for i, row in enumerate(attendance_data):
            course_name = row[1]
            
            # Re-navigate to the attendance page to ensure a clean state
            navigate_to_attendance_summary(driver)
            
            view_button_id = f'ContentPlaceHolder1_grdAttendanceReport_lblDel_{i}'
            
            # Now scrape the details for the current subject
            detailed_data = scrape_detailed_attendance(driver, course_name, view_button_id)
            save_detailed_attendance(course_name, detailed_data)

    except TimeoutException:
        return JSONResponse(status_code=504, content={"detail": "The university portal is not responding. Please try again later."})
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred. Please try again."})
    finally:
        if driver:
            driver.quit()

    return RedirectResponse(url="/attendance", status_code=303)

@app.get("/attendance", response_class=HTMLResponse)
async def display_attendance(request: Request):
    connection = connect_to_sqlite()
    cursor = connection.cursor()

    cursor.execute("SELECT name FROM user_info WHERE id = 1")
    result = cursor.fetchone()
    user_name = result[0] if result else "Unknown User"

    cursor.execute("SELECT * FROM attendance_table")
    rows = cursor.fetchall()
    cursor.close()
    connection.close()

    return templates.TemplateResponse("attendance.html", {
        "request": request,
        "user_name": user_name,
        "rows": rows
    })

@app.get("/detailed-attendance/{course_name}")
async def get_detailed_attendance(course_name: str):
    connection = sqlite3.connect("detailed_attendance.db")
    cursor = connection.cursor()

    table_name = sanitize_table_name(course_name)

    try:
        cursor.execute(f'SELECT * FROM "{table_name}"')
        rows = cursor.fetchall()
        columns = ['sl_no', 'lecture_date', 'hour', 'attendance_status', 'marked_by']
        detailed_data = [dict(zip(columns, row)) for row in rows]
        return JSONResponse(content={"data": detailed_data})
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
    finally:
        cursor.close()
        connection.close()

init_db()
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)

# Run this in terminal --> "    ngrok http 8000 --url "golden-organic-owl.ngrok-free.app"   "
