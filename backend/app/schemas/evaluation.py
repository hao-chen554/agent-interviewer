from pydantic import BaseModel, Field

"""
编写了评价接口的输入和输出的格式
"""


class EvaluationRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000, description="面试官提出的问题")

    answer: str = Field(min_length=1, max_length=5000, description="候选人给出的回答")


class EvaluationResponse(BaseModel):
    score: int = Field(ge=1, le=5, description="回答得分，范围为1到5")

    strengths: list[str] = Field(description="回答中的优点")

    weaknesses: list[str] = Field(description="回答中的需要改进的地方")

    suggestion: str = Field(description="针对候选人的改进建议")
