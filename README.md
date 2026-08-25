# Alethelyte

**Alethelyte** is a robust, full-stack data analysis and visualization platform. Engineered for secure, multi-tenant environments, the application leverages a "Bring Your Own Key" (BYOK) architecture to ensure isolated credential management and data privacy. 

The platform allows users to ingest tabular data, perform automated statistical analysis, execute natural language queries via LLM integration, and export comprehensive reports.

## System Architecture

The system is designed with a monolithic front-end/back-end hybrid architecture using Python, strictly adhering to clean code principles and data isolation.

*   **Presentation Layer:** Python-based reactive UI. State management is strictly isolated per session using internal session state tracking, preventing data bleed between concurrent users.
*   **Data Processing Engine:** Utilizes Pandas for highly optimized, vectorized operations. The engine supports numerical aggregation, categorical frequency mapping, and multi-dataset JOIN operations (Inner, Outer, Left, Right).
*   **Storage & Persistence:** 
    *   **User State:** SQLite relational database managing user credentials (SHA-256 hashed), subscription tiers, and token allocations.
    *   **Transient Data:** Uploaded CSV files and database queries are processed in-memory. No raw user data is permanently stored on the host server, ensuring compliance with data privacy standards.
*   **AI Integration Layer:** Connects to Large Language Models to route natural language queries against data schemas. The system intercepts and injects the user's personal API key at runtime to maintain zero-liability for the host infrastructure.
*   **Export Engine:** Bypasses standard iframe and CORS restrictions by utilizing raw Base64 HTML Data URIs for exporting OpenXML (Excel) and PDF reports directly to the client.

## Core Features

*   **Bring Your Own Key (BYOK) Security:** Zero hardcoded API keys. Users supply their own credentials via an encrypted session profile.
*   **Automated Statistical Analysis:** Real-time generation of numerical metrics (Mean, Median, Standard Deviation, Min, Max, Missing Values) and categorical frequency distributions.
*   **Dynamic Data Visualizations:** Integrated statistical data visualization libraries for dynamic chart generation (Bar, Line, Scatter, Histogram, Boxplot) based on user-selected axes.
*   **Multi-Dataset Merging:** SQL-style data joining capabilities directly within the client interface.
*   **Automated Reporting:** Single-click generation of comprehensive PDF and Excel reports containing schemas, statistical summaries, and visual plots.

## Prerequisites

To run this application locally, ensure the following dependencies are installed on your host machine:

*   Python 3.9 or higher
*   pip (Python package installer)
*   git

## Local Installation and Execution

Follow these steps to deploy the application on your local development server.

**1. Clone the Repository**
Navigate to your desired directory and clone the project codebase.
```bash
git clone https://github.com/your-username/Alethelyte.git
cd Alethelyte
```

**2. Create a Virtual Environment (Recommended)**
Isolate the project dependencies by creating a Python virtual environment.
```bash
python -m venv venv
source venv/bin/activate  # On Windows use: venv\Scripts\activate
```

**3. Install Dependencies**
Install the required packages from the dependency manifest.
```bash
pip install -r requirements.txt
```

**4. Execute the Application**
Initialize the local server.
```bash
streamlit run app.py
```

**5. Access the Platform**
Upon successful initialization, the terminal will output a local URL (typically http://localhost:8501). Open this URL in your web browser. 

## System Scalability and Future Roadmap

While the current iteration utilizes SQLite for embedded, zero-configuration deployment, the data access layer is strictly decoupled from the business logic. For enterprise scale-out, the architecture can be seamlessly migrated to:

*   **PostgreSQL / Cloud SQL:** For distributed, high-concurrency user management and ACID compliance across multiple nodes.
*   **Cloud Storage / Data Lakes:** For durable storage and chunked processing of massive datasets bypassing single-node in-memory constraints.
*   **Containerization:** The platform is natively compatible with Docker, allowing for immediate orchestration on Kubernetes or serverless containers like Google Cloud Run.
