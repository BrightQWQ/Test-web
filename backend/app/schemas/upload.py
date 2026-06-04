from pydantic import BaseModel


class UploadResponse(BaseModel):
    """文件上传响应模型。"""
    url: str
    filename: str
    type: str
