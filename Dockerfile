# Use a lightweight Python image
FROM python:3.9-slim-buster

# Set the working directory in the container
WORKDIR /app

# Copy requirements.txt and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the geckodriver executable
# Assuming geckodriver is in V17/browser_driver/geckodriver
COPY browser_driver/geckodriver /usr/local/bin/geckodriver
RUN chmod +x /usr/local/bin/geckodriver

# Set the GECKODRIVER_PATH environment variable
ENV GECKODRIVER_PATH="/usr/local/bin/geckodriver"

# Copy the rest of the application code
COPY . .

# Expose the port the application runs on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
