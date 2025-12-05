"""
数据加载器模块

负责从各种数据源加载和预处理数据，支持多种格式：
- Excel (.xlsx)
- .dta 格式
- CSV (.csv)

提供数据预览、统计摘要和格式转换功能。
"""

import pandas as pd
import numpy as np
import os
from typing import Dict, Any, Tuple
import json


class DataLoader:
    """
    数据加载器类
    负责数据文件的读取、格式转换、统计摘要生成，
    以及为MATLAB分析准备数据文件。
    """
    
    def __init__(self):
        """初始化数据加载器"""
        self.supported_formats = ['csv', 'xlsx', 'dta']  # 支持的文件格式
        self.loaded_data = None      # 加载的数据DataFrame
        self.data_info = None        # 数据统计摘要信息
        self.data_file_path = None   # 数据文件路径
        self.original_file_path = None  # 原始数据文件路径
    
    def load_external_data(self, file_path: str, session_dir: str = None) -> Tuple[bool, str]:
        """
        加载外部数据集文件
        
        Args:
            file_path (str): 数据文件路径
            session_dir (str, optional): 会话目录，用于隔离不同用户的数据
            
        Returns:
            Tuple[bool, str]: (成功标志, 结果消息)
        """
        try:
            file_ext = os.path.splitext(file_path)[1].lower()
            
            # 保存原始文件路径
            self.original_file_path = file_path
            
            # 根据文件扩展名选择相应的加载方法
            if file_ext == '.xlsx':
                # 使用engine='openpyxl'并指定编码
                self.loaded_data = pd.read_excel(file_path, engine='openpyxl')
            elif file_ext == '.dta':
                self.loaded_data = pd.read_stata(file_path)
            elif file_ext == '.csv':
                self.loaded_data = pd.read_csv(file_path)
            else:
                return False, f"不支持的文件格式: {file_ext}，请使用 .xlsx, .dta 或 .csv 格式"
            
            # 生成数据统计摘要
            self.data_info = self.generate_data_summary()
            
            # 将数据保存为MATLAB可访问的格式
            self.save_data_for_matlab(session_dir)
            
            return True, f"数据加载成功！数据集包含 {len(self.loaded_data)} 行，{len(self.loaded_data.columns)} 列"
            
        except Exception as e:
            return False, f"数据加载失败: {str(e)}"

    def save_data_for_matlab(self, session_dir: str = None):
        """
        将数据保存到MATLAB可访问的位置
        
        保存两种格式：
        1. CSV格式：通用性好，支持Unicode，MATLAB可以直接读取
        2. MAT格式：MATLAB原生格式，性能更好
        
        Args:
            session_dir (str, optional): 会话目录，用于隔离不同用户的数据
        """
        if self.loaded_data is None:
            return
        
        from config import config
        
        # 确定保存目录
        if session_dir:
            # 使用会话特定的目录
            session_mcp_dir = config.get_session_mcp_dir(session_dir)
            matlab_work_dir = os.path.join(session_mcp_dir, "matlab-mcp-tmp")
        else:
            # 使用默认目录
            matlab_work_dir = config.mcp_tmp_dir
        
        # 确保目录存在
        os.makedirs(matlab_work_dir, exist_ok=True)
        
        # 保存为CSV格式（通用性好，MATLAB可以直接读取）
        csv_path = os.path.join(matlab_work_dir, "current_data.csv")
        try:
            # 尝试使用utf-8编码保存
            self.loaded_data.to_csv(csv_path, index=False, encoding='utf-8')
            print(f"✅ CSV文件已保存 (utf-8): {csv_path}")
        except UnicodeEncodeError as e:
            print(f"⚠️  utf-8编码失败: {e}")
            try:
                # 如果utf-8失败，尝试使用latin-1编码
                self.loaded_data.to_csv(csv_path, index=False, encoding='latin-1')
                print(f"✅ CSV文件已保存 (latin-1): {csv_path}")
            except UnicodeEncodeError as e2:
                print(f"❌ latin-1编码失败: {e2}")
                try:
                    # 如果latin-1也失败，尝试使用utf-8-sig编码
                    self.loaded_data.to_csv(csv_path, index=False, encoding='utf-8-sig')
                    print(f"✅ CSV文件已保存 (utf-8-sig): {csv_path}")
                except Exception as e3:
                    print(f"❌ 所有编码尝试都失败: {e3}")
                    raise
        
        # 保存为MAT格式（MATLAB原生格式，性能更好）
        mat_path = os.path.join(matlab_work_dir, "current_data.mat")
        try:
            # 尝试导入scipy以保存.mat文件
            import scipy.io as sio
            # 将DataFrame转换为字典格式，使用ASCII安全的列名
            data_dict = {}
            column_names = []
            for i, col in enumerate(self.loaded_data.columns):
                # 创建ASCII安全的变量名
                safe_col_name = f"col_{i+1}"
                data_dict[safe_col_name] = self.loaded_data[col].values
                # 保存原始列名和映射关系
                column_names.append(str(col))  # 确保转换为字符串
            
            # 添加列名映射信息
            data_dict['column_names'] = column_names
            data_dict['column_mapping'] = {f"col_{i+1}": str(col) for i, col in enumerate(self.loaded_data.columns)}
            
            sio.savemat(mat_path, data_dict)
            print(f"✅ MATLAB格式文件已保存: {mat_path}")
            print(f"⚠️  注意：由于列名包含非ASCII字符，已使用col_1, col_2等安全变量名")
        except ImportError:
            print("⚠️  scipy未安装，无法保存MAT格式文件")
        except Exception as e:
            print(f"⚠️  保存MAT格式文件失败: {e}")
            # 继续执行，CSV文件已经保存成功
        
        self.data_file_path = csv_path
        print(f"📁 数据已保存到: {csv_path}")

    def generate_data_summary(self) -> Dict[str, Any]:
        """
        生成数据集的详细统计摘要
        
        Returns:
            Dict[str, Any]: 包含以下信息的字典：
            - shape: 数据维度 (行数, 列数)
            - columns: 列名列表
            - dtypes: 列数据类型
            - missing_values: 每列缺失值数量
            - sample_data: 前5行样本数据
            - basic_stats: 基本统计信息（数值型和分类变量）
        """
        if self.loaded_data is None:
            return {}
        
        df = self.loaded_data
        
        summary = {
            "shape": df.shape,
            "columns": list(df.columns),
            "dtypes": df.dtypes.to_dict(),
            "missing_values": df.isnull().sum().to_dict(),
            "sample_data": df.head(5).to_dict('records'),  # 前5行样本数据
            "basic_stats": {}
        }
        
        # 数值型变量的基本统计
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        if len(numeric_cols) > 0:
            summary["basic_stats"]["numeric"] = df[numeric_cols].describe().to_dict()
        
        # 分类变量的基本统计
        categorical_cols = df.select_dtypes(include=['object']).columns
        if len(categorical_cols) > 0:
            summary["basic_stats"]["categorical"] = {}
            for col in categorical_cols:
                summary["basic_stats"]["categorical"][col] = {
                    "unique_count": df[col].nunique(),
                    "top_values": df[col].value_counts().head(5).to_dict()
                }
        
        return summary

    def get_data_sample_for_ai(self, n_rows: int = 10) -> str:
        """
        获取数据样本供AI分析使用
        
        Args:
            n_rows (int): 样本行数，默认为10行
            
        Returns:
            str: 格式化后的数据样本字符串
        """
        if self.loaded_data is None:
            return "尚未加载数据"
        
        sample_df = self.loaded_data.head(n_rows)
        sample_str = sample_df.to_string(index=False)
        
        return f"数据样本（前{n_rows}行）:\n{sample_str}"

    def get_data_summary_for_ai(self) -> str:
        """
        获取数据梗概信息供AI分析使用
        
        Returns:
            str: 格式化后的数据摘要字符串，包含：
            - 数据维度
            - 变量列表
            - 缺失值情况
            - 变量类型
            - 数值型和分类变量统计
        """
        if self.data_info is None:
            return "尚未生成数据梗概"
        
        info = self.data_info
        summary = f"""
数据集梗概信息:
- 数据维度: {info['shape'][0]} 行 × {info['shape'][1]} 列
- 变量列表: {', '.join(info['columns'])}
- 缺失值情况: {sum(info['missing_values'].values())} 个缺失值

变量类型:
"""
        
        for col, dtype in info['dtypes'].items():
            summary += f"  - {col}: {dtype}\n"
        
        # 数值型变量统计
        if 'numeric' in info['basic_stats']:
            summary += "\n数值型变量统计:\n"
            for col in info['basic_stats']['numeric'].keys():
                stats = info['basic_stats']['numeric'][col]
                summary += f"  - {col}: 均值={stats.get('mean', 'N/A'):.2f}, 标准差={stats.get('std', 'N/A'):.2f}\n"
        
        # 分类变量统计
        if 'categorical' in info['basic_stats']:
            summary += "\n分类变量统计:\n"
            for col, stats in info['basic_stats']['categorical'].items():
                summary += f"  - {col}: {stats['unique_count']} 个唯一值\n"
        
        return summary

    def get_data_preview(self, file_path: str, session_dir: str = None) -> Dict[str, Any]:
        """
        获取数据预览信息，用于前端展示
        
        Args:
            file_path (str): 数据文件路径
            session_dir (str, optional): 会话目录
            
        Returns:
            Dict[str, Any]: 包含数据预览信息的字典，可JSON序列化
        """
        try:
            # 加载数据
            success, load_result = self.load_external_data(file_path, session_dir)
            if not success:
                return {"error": load_result}
            
            # 生成数据统计摘要
            data_summary = self.generate_data_summary()
            
            # 创建可JSON序列化的预览数据
            preview = self._create_json_serializable_preview(data_summary, file_path)
            
            # 测试JSON序列化
            try:
                json.dumps(preview)
                print("✅ 数据预览JSON序列化测试通过")
            except Exception as json_error:
                print(f"❌ 数据预览JSON序列化失败: {json_error}")
                # 返回错误信息
                preview = {"error": f"JSON序列化失败: {str(json_error)}"}
            
            return preview
            
        except Exception as e:
            print(f"❌ 数据预览生成失败: {str(e)}")
            return {"error": f"数据预览生成失败: {str(e)}"}

    def _create_json_serializable_preview(self, data_summary: Dict, file_path: str) -> Dict[str, Any]:
        """创建可JSON序列化的数据预览"""
        import json
        import numpy as np
        import pandas as pd
        
        def convert_value(obj):
            """递归转换值为JSON可序列化的类型"""
            # 首先检查NaN值 - 使用更全面的检查
            if isinstance(obj, float) and np.isnan(obj):
                return None
            
            # 检查pandas NaN
            try:
                if pd.isna(obj):
                    return None
            except:
                pass
            
            # 检查numpy NaN
            if isinstance(obj, (np.floating, np.integer)):
                if np.isnan(obj):
                    return None
                return float(obj) if isinstance(obj, np.floating) else int(obj)
            
            if obj is None:
                return None
            elif isinstance(obj, (int, str, bool)):
                return obj
            elif isinstance(obj, float):
                # 再次检查float类型的NaN
                if np.isnan(obj):
                    return None
                return obj
            elif isinstance(obj, np.ndarray):
                return obj.tolist()
            elif hasattr(obj, 'dtype'):
                # 处理pandas dtype对象
                return str(obj)
            elif isinstance(obj, dict):
                return {k: convert_value(v) for k, v in obj.items()}
            elif isinstance(obj, (list, tuple)):
                return [convert_value(item) for item in obj]
            else:
                # 其他类型转换为字符串
                try:
                    return str(obj)
                except:
                    return f"<unserializable: {type(obj)}>"
        
        # 转换数据梗概
        preview = {
            "filename": os.path.basename(file_path),
            "shape": convert_value(data_summary.get("shape", (0, 0))),
            "columns": convert_value(data_summary.get("columns", [])),
            "dtypes": convert_value(data_summary.get("dtypes", {})),
            "missing_values": convert_value(data_summary.get("missing_values", {})),
            "sample_data": convert_value(data_summary.get("sample_data", [])),
            "basic_stats": convert_value(data_summary.get("basic_stats", {}))
        }
        
        return preview
