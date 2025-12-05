# 数据分析平台

## 环境要求

### 系统要求
- **操作系统**: macOS, Windows（路径编码有问题）
- **Python**: 3.9 或更高版本
- **Node.js**: 用于 WebSocket 通信

### Python 依赖包
请确保安装以下 Python 包：


```bash
pip install -r requirements.txt
```

### 环境变量配置
1. 复制环境变量模板文件：
   ```bash
   cp .env.example .env
   ```

2. 编辑 `.env` 文件，配置以下变量：
   ```env
   # LLM API 配置
   LLM_API_KEY=your_api_key_here
   LLM_BASE_URL=https://api.example.com
   LLM_MODEL=your_model_name
   
   # 工作目录配置
   WORK_DIR=.
   MAX_ITERATIONS=50
   
   # 软件路径配置
   STATA_PATH=auto
   ```

## 运行流程

### 1. 启动应用
使用启动脚本运行应用：

```bash
python run.py
```

或者手动启动：

```bash
cd Web_app
python app.py
```

### 2. 访问应用
应用启动后，在浏览器中访问：
```
http://localhost:8081
```

### 3. 使用流程
1. **上传数据文件**：支持 .xlsx、.dta、.csv 格式
2. **输入分析需求**：描述您想要进行的分析任务
3. **选择执行模式**：分步执行或自动执行
4. **查看分析结果**：实时查看分析进度和最终报告

### 4. 停止应用
在终端中按 `Ctrl+C` 停止应用。

## 注意事项
- 确保网络连接正常，以便调用 LLM API
- 上传文件大小限制为 100MB
- 分析过程中请勿关闭浏览器窗口
