# 🌞 GridWeave AI – AI-Powered Solar Energy Marketplace

**GridWeave AI** is an intelligent solar energy marketplace that connects renewable energy producers with businesses through Virtual Power Purchase Agreements (VPPAs).

The platform uses Machine Learning to forecast solar energy generation, intelligently allocate energy to active contracts, and automate billing and payment reconciliation.

It provides a transparent and data-driven ecosystem where solar plant owners can sell their generated energy and businesses can access clean energy based on their requirements.

---

## 🚀 Key Features

### 1. Seller Dashboard
- Monitor registered solar plants and their installed capacity.
- Track daily energy generation and delivery.
- Visualize historical generation data.
- View 48-hour solar energy forecasts.
- Manage earnings, invoices, and active contracts.

### 2. Buyer Dashboard
- Explore available solar plants in the marketplace.
- Discover suitable plants based on energy requirements.
- Propose, negotiate, and accept energy contracts.
- Track active contracts and energy allocation.
- Manage payments and view transaction history.

### 3. AI-Based Solar Energy Forecasting
- Uses a LightGBM irradiance forecasting model.
- Trained on approximately 2.5 years of Maharashtra weather data.
- Generates forecasts for the next 48 hours.
- Uses ML-based predictions for the first 24 hours and weather service forecasts for the remaining period.
- Provides low and high forecast estimates.

### 4. Intelligent Energy Allocation
- Allocates generated solar energy to active contracts on an hourly basis.
- Matches available energy with buyer requirements.
- Tracks generated and delivered energy.
- Maintains energy allocation records.

### 5. Automated Billing and Payments
- Generates invoices based on allocated energy and contract pricing.
- Provides downloadable invoice PDFs.
- Supports payment processing in test mode.
- Generates payment receipts.
- Reconciles billing records between the ML pipeline and backend.

### 6. AI-Based Recommendations
- Ranks solar plants according to buyer requirements.
- Considers energy demand, plant capacity, pricing, and location.
- Provides recommendation scores and reasons.

### 7. Admin Dashboard
- Monitor users and active contracts.
- Track total contracted energy and collected payments.
- Monitor invoices and transactions.
- Generate CSV and PDF reports.
- View security audit logs and backend health status.

---

## 🏗️ System Architecture

The GridWeave AI workflow follows this architecture:

```text
        Weather Data
             |
             ▼
    Data Collection Pipeline
             |
             ▼
     ML Forecasting Model
          (LightGBM)
             |
             ▼
     Solar Energy Forecast
             |
             ▼
     Intelligent Allocation
             |
             ▼
      Contract Management
             |
             ▼
      Automated Billing
             |
             ▼
     Invoice & Reconciliation
             |
             ▼
       FastAPI Backend
             |
             ▼
       React Frontend
             |
      ┌──────┼──────┐
      ▼      ▼      ▼
    Seller  Buyer  Admin
```

---

## 🛠️ Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, JavaScript |
| Backend | Python, FastAPI |
| Machine Learning | Python, LightGBM |
| Data Processing | Pandas, NumPy |
| Weather Data | Weather API |
| Database | PostgreSQL |
| API Communication | REST API |
| Data Visualization | Interactive Charts |
| Version Control | Git and GitHub |

---

## ⚙️ Installation and Setup

### Prerequisites

Make sure the following tools are installed:

- Python 3.10 or later
- Node.js and npm
- PostgreSQL
- Git
- A code editor such as Visual Studio Code

### Step 1: Clone the Repository

```bash
git clone https://github.com/ShreyaShelar08/GridweaveAI.git
```

Navigate to the project directory:

```bash
cd GridweaveAI
```

### Step 2: Backend Setup

Open a terminal and navigate to the backend directory:

```bash
cd GridWeave_Backend
```

Create a Python virtual environment:

```bash
python -m venv venv
```

Activate the environment in Windows PowerShell:

```powershell
.\venv\Scripts\Activate
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Configure the backend environment variables in the `.env` file.

Start the FastAPI server:

```bash
uvicorn app.main:app --reload
```

Backend API:

```text
http://localhost:8000
```

Health Check:

```text
http://localhost:8000/health
```

### Step 3: Frontend Setup

Open another terminal:

```bash
cd GridWeave_Frontend_MVP
```

Install the required dependencies:

```bash
npm install
```

Configure the frontend `.env` file with the required API configuration.

Start the development server:

```bash
npm run dev
```

Frontend URL:

```text
http://localhost:5173
```

### Step 4: Machine Learning Pipeline Setup

Open another terminal:

```bash
cd gridweave_ml_project
```

Create and activate a virtual environment if required:

```bash
python -m venv venv
```

```powershell
.\venv\Scripts\Activate
```

Install the required dependencies:

```bash
pip install -r requirements.txt
```

Configure the ML environment variables in the `.env` file.

---

## 🤖 Running the ML Pipeline

The ML pipeline handles weather data collection, energy generation simulation, contract allocation, backend synchronization, and solar energy forecasting.

### 1. Fetch Weather Data

```bash
python -m gridweave_ml.cli fetch-weather
```

Fetches weather information required for solar energy forecasting.

### 2. Run the Daily Pipeline

```bash
python -m gridweave_ml.cli daily
```

The daily pipeline performs the following operations:

- Collects weather data.
- Processes and simulates solar plant meter readings.
- Allocates generated energy to active contracts.
- Sends energy readings to the backend.
- Generates the next 48-hour forecast.

The pipeline also handles duplicate readings to prevent unnecessary database entries.

### 3. Run the Billing Reconciliation

```bash
python -m gridweave_ml.cli billing --month 2026-11
```

This command compares the ML pipeline's billing calculations with the backend's invoice records to verify billing accuracy.

A successful reconciliation returns:

```text
status: reconciled
```

---

## 🔄 Application Workflow

1. **Plant Registration:** Solar plant owners register their plants with capacity and location details.

2. **Marketplace Discovery:** Buyers explore available solar plants and receive AI-based recommendations.

3. **Contract Negotiation:** Buyers propose contracts, sellers can counter the offers, and both parties agree on the final terms.

4. **Energy Forecasting:** The ML pipeline predicts solar energy generation using weather data and the LightGBM model.

5. **Energy Allocation:** Generated energy is assigned to active contracts on an hourly basis.

6. **Invoice Generation:** The system calculates the payable amount based on delivered energy and agreed contract pricing.

7. **Payment Processing:** Buyers can make test payments and download payment receipts.

8. **Admin Monitoring:** Administrators monitor users, contracts, transactions, reports, and system health.

---

## 🔐 Environment Configuration

The project uses environment variables to manage sensitive information and application configurations.

Create the required `.env` files in the respective project directories.

Typical configurations may include:

```env
DATABASE_URL=your_database_url
API_BASE_URL=your_backend_url
WEATHER_API_KEY=your_weather_api_key
```

Use the actual variable names required by each component's configuration.

**Important:** Never upload actual API keys, database credentials, passwords, or other secrets to GitHub. Keep `.env` files in `.gitignore`.

---

## 🧪 Real-Time and Simulated Components

| Component | Implementation |
|---|---|
| Weather Data | Live weather service |
| Solar Forecasting | LightGBM ML model |
| Energy Allocation | Automated pipeline |
| Contract Management | Functional workflow |
| Billing | Automated calculation and reconciliation |
| Invoice and Receipt | PDF generation |
| Plant Meter Readings | Simulated |
| Payment Gateway | Simulated test payment |

The project currently uses simulated solar meter readings because physical inverter integration is not yet implemented. Similarly, payments are processed through a simulated test gateway.

---

## 🔮 Future Scope

- Integration with real solar inverters for live energy monitoring.
- Continuous model training with updated weather and generation data.
- Development of advanced day-ahead forecasting models.
- Integration with real payment gateways.
- Cloud deployment and production-level scalability.
- Improved energy optimization and demand prediction.
- Integration with additional renewable energy sources.

---

## 👩‍💻 Team Contributions

**Project: GridWeave AI**

| Team Member | Responsibility |
|---|---|
| Shreya Shelar | Machine Learning and Data Pipeline |
| Srushti | Backend Development |
| Yash | Frontend Development and Research |

---

## 🎯 Project Objective

The main objective of GridWeave AI is to simplify renewable energy trading by combining Artificial Intelligence, Machine Learning, and web technologies.

By connecting solar energy producers with businesses, the platform aims to make clean energy trading more accessible, transparent, efficient, and data-driven.

---

**Developed as a Final Year Engineering Project**  
**Branch:** Artificial Intelligence and Data Science  
**Project Name:** GridWeave AI
