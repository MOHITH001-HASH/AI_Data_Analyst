# AI Data Analyst Application

## Overview

The AI Data Analyst Application is an intelligent web-based data analytics platform developed using Python and Streamlit. The application enables users to upload CSV files or SQLite databases and analyze them using natural language queries. It combines traditional data analysis techniques with Generative AI to simplify the process of extracting insights from structured datasets.

The system performs data cleaning, statistical analysis, descriptive summaries, and interactive visualizations. It integrates the Google Gemini API to convert user queries into executable Python code, allowing users to perform advanced analysis without writing SQL or Python code. To improve reliability, the application includes a Pandas-based fallback mechanism that provides analytical results even when the AI service is unavailable.

---

# Objectives

- Develop an intelligent data analysis platform for structured datasets.
- Allow users to analyze datasets using natural language.
- Support both CSV files and SQLite databases.
- Provide automated data cleaning and preprocessing.
- Generate statistical summaries and descriptive analytics.
- Visualize data through interactive charts.
- Ensure continuous functionality through a Pandas-based fallback system.

---

# Features

## Data Upload

- Upload CSV datasets.
- Upload SQLite database files.
- Read and process structured data automatically.

## Data Cleaning

- Detect duplicate records.
- Remove duplicate entries.
- Detect missing values.
- Replace missing numerical values using mean imputation.

## Data Preview

- Display the first five records of the uploaded dataset.
- Allow users to verify dataset structure before analysis.

## Statistical Analysis

Generate descriptive statistics including:

- Count
- Mean
- Median
- Mode
- Standard Deviation
- Variance
- Minimum Value
- Maximum Value
- Quartiles

## Data Visualization

Generate visual representations of the uploaded dataset including:

- Histograms
- Bar Charts
- Statistical Distribution Graphs

(Future versions can include Heatmaps, Scatter Plots, Box Plots, Line Charts, and Pie Charts.)

## AI Powered Query Processing

Users can ask questions such as:

- What is the total sales?
- Show average profit.
- Find the highest revenue.
- Display top performing products.

The application converts these natural language queries into executable Python code using Google Gemini.

## Pandas Fallback Engine

If the AI model becomes unavailable because of quota limits, API errors, or network failures, the application automatically switches to a Pandas-based analytical engine to answer common statistical queries.

---

# System Workflow

```
User Uploads Dataset
        │
        ▼
Read CSV / SQLite Database
        │
        ▼
Data Cleaning
        │
        ▼
Data Preview
        │
        ▼
Statistical Analysis
        │
        ▼
Data Visualization
        │
        ▼
Natural Language Query
        │
        ▼
Google Gemini API
        │
        ▼
Generated Python Analysis Code
        │
        ▼
Execute Code Safely
        │
        ▼
Display Results
```

---

# Technologies Used

## Programming Language

- Python

## Framework

- Streamlit

## Libraries

### Pandas

Used for:

- Reading CSV files
- Reading SQLite query results
- Data cleaning
- Data preprocessing
- Data manipulation
- Statistical analysis
- DataFrame operations

### SQLite3

Used for:

- Connecting to SQLite databases
- Executing SQL queries
- Reading database tables
- Loading database records into DataFrames

### Google Gemini API

Used for:

- Natural language processing
- AI-assisted code generation
- Dynamic data analysis
- Query interpretation

### Matplotlib

Used for:

- Histogram generation
- Bar chart generation
- Plot rendering
- Visualization output

### Seaborn

Used for:

- Statistical visualizations
- Distribution plots
- Enhanced graphical representation

### NumPy

Used for:

- Numerical computations
- Mathematical operations
- Supporting statistical calculations

---

# Project Architecture

```
                User
                  │
                  ▼
           Streamlit Interface
                  │
      ┌───────────┴───────────┐
      │                       │
      ▼                       ▼
 CSV Dataset             SQLite Database
      │                       │
      └───────────┬───────────┘
                  ▼
             Pandas DataFrame
                  │
        ┌─────────┼─────────┐
        │         │         │
        ▼         ▼         ▼
 Cleaning   Statistics  Visualization
                  │
                  ▼
          User Natural Language Query
                  │
                  ▼
         Google Gemini API
                  │
                  ▼
      Generated Python Analysis Code
                  │
                  ▼
          Secure Code Execution
                  │
                  ▼
         Display Results to User
```

---

# Modules

## User Interface Module

Responsible for:

- File uploads
- User interactions
- Displaying tables
- Displaying charts
- Displaying AI responses

Technology Used:

- Streamlit

---

## Data Processing Module

Responsible for:

- Reading datasets
- Cleaning data
- Data manipulation
- Statistical computations

Technology Used:

- Pandas
- NumPy

---

## Database Module

Responsible for:

- Connecting SQLite databases
- Reading database tables
- Executing SQL queries

Technology Used:

- SQLite3

---

## AI Processing Module

Responsible for:

- Receiving user questions
- Understanding natural language
- Generating executable Python code

Technology Used:

- Google Gemini API

---

## Visualization Module

Responsible for:

- Histogram generation
- Bar chart generation
- Statistical visualizations

Technology Used:

- Matplotlib
- Seaborn

---

# Challenges Faced

- Handling CSV files with different encodings.
- Supporting both CSV and SQLite within a single application.
- Executing AI-generated Python code safely.
- Managing API failures and quota limitations.
- Providing reliable fallback analysis using Pandas.
- Maintaining a simple and user-friendly interface.

---

# Future Enhancements

- Correlation Heatmaps
- Scatter Plots
- Box Plots
- Line Charts
- Pie Charts
- Automatic Dashboard Generation
- PDF Report Generation
- Export Analytical Reports
- Multi-file Analysis
- Cloud Database Support
- Role-based Authentication
- Interactive Dashboard Filters

---

# Installation

## Clone the Repository

```bash
git clone https://github.com/your-username/AI-Data-Analyst.git
```

## Navigate to the Project

```bash
cd AI-Data-Analyst
```

## Install Dependencies

```bash
pip install -r requirements.txt
```

## Run the Application

```bash
streamlit run app.py
```

---

# Requirements

```
streamlit
pandas
numpy
matplotlib
seaborn
google-genai
```

---

# Sample Dataset Support

Supported file formats include:

- CSV
- SQLite Database

---

# Skills Demonstrated

- Python Programming
- Data Analysis
- Data Cleaning
- Data Preprocessing
- Statistical Analysis
- Data Visualization
- SQL
- Database Integration
- Streamlit Development
- Artificial Intelligence Integration
- Natural Language Processing
- Prompt Engineering
- API Integration
- Exception Handling
- Software Development
- Problem Solving

---

# Conclusion

The AI Data Analyst Application demonstrates the integration of artificial intelligence with traditional data analytics techniques to provide an intuitive and efficient analytical platform. By combining Streamlit, Pandas, SQLite, Google Gemini API, Matplotlib, and Seaborn, the application enables users to perform advanced data analysis using natural language while maintaining reliability through a robust fallback mechanism. The project showcases practical skills in software development, AI integration, data engineering, statistical analysis, and visualization, making it suitable for academic, research, and professional data analytics use cases.
