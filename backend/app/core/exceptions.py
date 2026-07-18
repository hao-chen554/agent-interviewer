class ModelError(Exception):
    """模型调用相关错误的基类"""


class ModelServiceError(ModelError):
    """模型服务不可用、超时或请求失败"""


class ModelResponseError(ModelError):
    """模型返回内容为空或不符合预期格式"""
