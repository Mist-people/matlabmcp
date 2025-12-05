# **Intelligent Data Analysis Platform**

<div align="center">
  <img src="img/ES.png" alt="Logo" height="100" hspace="10">
  <img src="img/EasyStata.png" alt="Interface" height="80" hspace="10">
</div>

# **Project Overview**

**Intelligent Data Analysis Platform** is an AI-powered web application for automated data analysis.
Through an intelligent multi-agent system, the platform generates, executes, and evaluates workflows, enabling complete statistical analysis pipelines—including descriptive statistics, data cleaning, regression modeling, diagnostics, and reporting.

It is designed for researchers and practitioners who rely on data analysis for empirical research but require higher automation, better reproducibility, and improved analytical quality.

* **🚀 Efficiency Boost**: Automatically generates and executes code while allowing users to extend or reproduce the entire workflow.
* **📊 Higher Quality Analysis**: Produces structured, professionally informed analysis steps and prevents common analytical errors.
* **🔗 Deep Integration with MCP**: Leverages the Model Context Protocol for reliable, high-performance execution directly from Python.

## **Usage Example**
1. Demonstration using official dataset `auto.dta`[Data Analysis Project Demonstration](https://www.bilibili.com/video/BV1G7SeBrE8x/?spm_id_from=333.1387.homepage.video_card.click&vd_source=fcbccc138adee37c91b4ed80b1a2e881)


<div align="center">
  <img src="Test/web_en.png" alt="web screenshot" height="600" hspace="10">
</div>


---

# **📑 Table of Contents**

* [Features](#features)
* [Quick Start](#quick-start)

  * [Requirements](#requirements)
  * [Supported Platforms](#supported-platforms)
  * [Installation](#installation)
  * [Path Auto-Detection](#path-auto-detection)
* [User Guide](#user-guide)
* [Project Structure](#project-structure)
* [Launch Instructions](#launch-instructions)
* [Technical Architecture](#technical-architecture)
* [Troubleshooting](#troubleshooting)
* [License](#license)
* [Contact](#contact)

---

# **Features**

* 🚀 **Intelligent Data Analysis** — AI-driven, step-wise analysis with detailed interpretations
* 📊 **Multi-format Data Support** — `.xlsx`, `.dta`, `.csv`
* 🤖 **Multiple Execution Modes** — step-by-step or fully automated workflows
* 🔄 **Real-time Interaction** — WebSocket-based live output streaming
* 📈 **Automated Reporting** — Generates structured reports with results and visualizations
* 🛠️ **MCP Integration** — Reliable and efficient execution of commands

---

# **Quick Start**

## **Requirements**

* Python (3.9+ recommended)
* Data analysis software
* Node.js
* Internet access for LLM API calls

## **Supported Platforms**

* **macOS** — fully supported
* **Windows** — partial support; some path and encoding issues may remain

---

## **Installation**

### 1. Clone the Repository

```bash
git clone https://github.com/Mist-people/DataAnalysisPlatform.git
cd DataAnalysisPlatform
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

> **Privacy Notice:**
> A `.env.example` template is provided. Never commit a `.env` file containing real API keys.

#### a. Create your `.env` file

```bash
cp .env.example .env
```

#### b. Edit the `.env` file

```env
# LLM API Configuration
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.openai.com/v1
LLM_MODEL=gpt-4

# Working Directory
WORK_DIR=.
MAX_ITERATIONS=10

# Configuration
STATA_PATH=auto
```

#### c. Security Notes

* `.env` is already listed in `.gitignore`
* Do not hard-code API keys in the codebase
* Rotate API keys periodically

### Environment Variables Summary

| Variable         | Description                  | Default                     |
| ---------------- | ---------------------------- | --------------------------- |
| `LLM_API_KEY`    | API key for the LLM provider | Required                    |
| `LLM_BASE_URL`   | Base URL for LLM API         | `https://api.openai.com/v1` |
| `LLM_MODEL`      | Model to be used             | `gpt-4`                     |
| `WORK_DIR`       | Working directory            | `.`                         |
| `MAX_ITERATIONS` | Maximum agent iterations     | `10`                        |
| `STATA_PATH`     | Executable path        | `auto`                      |

---

## **Path Auto-Detection**

The system automatically scans for:

* **Installation paths** for macOS, Windows, and Linux
* **Working directory** (based on project root)
* **Temporary file directory** (system temp or project-specific)

If the software is not detected automatically, manually configure the path in `.env`.

---

# **User Guide**

## 1. Upload a Data File

Supported formats:

* `.xlsx`
* `.dta`
* `.csv`
  Maximum size: **100 MB**

A preview is displayed after upload.

## 2. Specify Analysis Requirements

Multiple instructions can be provided, separated by new lines or semicolons.

**Example:**

```
1. Perform descriptive statistics
2. Clean and preprocess the data
3. Build an appropriate statistical model
```

## 3. Select Execution Mode

* **Step-by-Step Execution** — user controls each stage
* **Automatic Execution** — full workflow generated and executed
* **Re-run Analysis** — reset and start a new analysis session

## 4. View Results

* **Real-time console** with outputs
* **Step logs** for each analytical stage
* **Final report** including tables, charts, and interpretations

---

# **Project Structure**

```
DataAnalysisPlatform/
├── .env.example
├── .gitignore
├── Agents/
│   ├── base_agent.py
│   ├── data_loader.py
│   ├── external_data_analysis_agent.py
│   ├── llm_client.py
│   ├── log_analysis_agent.py
│   ├── report_generator.py
│   ├── session_manager.py
│   └── tool_executor.py
├── MCP/
│   ├── agent.py
│   └── server.py
├── Templates/
│   └── index.html
├── Web_app/
│   ├── app.py
│   ├── routes/
│   ├── services/
│   ├── utils/
│   └── websocket/
├── config.py
├── img/
│   ├── ES.png
│   └── EasyStata.png
├── run.py
├── mcp-folder/
└── uploads/
```

---

# **Launch Instructions**

## **Recommended: Start via Launcher Script**

```bash
python run.py
```

Or on macOS/Linux:

```bash
chmod +x run.py
./run.py
```

## **Manual Start**

```bash
cd Web_app
python app.py
# Visit http://localhost:8081
```

---

# **Technical Architecture**

## **Frontend**

* HTML5 / CSS3 / JavaScript
* Socket.IO real-time communication
* Responsive layout

## **Backend**

* Flask
* Flask-SocketIO
* Multi-agent orchestration
* MCP integration

## **Data Analysis**

* Automated LLM-generated code
* Robust error handling
* Command-level logging and review

---

# **Troubleshooting**

### **1. Software Not Found**

* Verify software installation
* Check `STATA_PATH`
* Use `auto` for detection, or specify full path manually

### **2. LLM API Request Fails**

* Confirm `LLM_API_KEY`
* Check internet connection
* Verify API quota and rate limits

### **3. File Upload Errors**

* Ensure supported format
* Check file size (<100MB)
* Verify disk space

### **4. Analysis Hangs**

* Check MCP process
* Inspect console output
* Restart the application if necessary

### **Log Files**

* `mcp/execution.log` — detailed execution logs
* Console output — real-time process monitoring

---

# **License**

This project is released under the **MIT License**.

---

# **Contact**

For issues or suggestions:

* Submit a GitHub Issue
* Or email the project maintainer: **[xiaokeyin@mail.dlut.edu.cn](mailto:xiaokeyin@mail.dlut.edu.cn)**
