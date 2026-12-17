"""对已整理好的岗位信息进行地区筛选，不推断用户所在地。"""
from dataclasses import dataclass


@dataclass(frozen=True)
class JobLocation:
    mode: str = ""  # 远程、混合、现场；空表示未知
    company_city: str = ""  # 仅展示
    work_cities: tuple[str, ...] = ()  # 可选到岗城市
    remote_scope: str = ""  # 全球、全国、限城市
    country: str = ""  # “全国”所指的国家
    remote_cities: tuple[str, ...] = ()


def check_location(job, *, country="", city="", remote_only=True, wanted=()):
    """city 和 country 是实际远程办公地，wanted 是允许到岗的城市。"""
    if job.mode in ("现场", "混合"):
        if remote_only:
            return "冲突", "岗位要求到岗"
        if not wanted:
            return "满足", "未限制到岗城市"
        if not job.work_cities:
            return "待确认", "缺少实际到岗城市"
        if set(wanted).intersection(job.work_cities):
            return "满足", "有可接受的到岗城市"
        return "冲突", "实际到岗城市不在选择范围"
    if job.mode != "远程":
        return "待确认", "工作方式不明确"
    if job.remote_scope == "全球":
        return "满足", "全球远程"
    if job.remote_scope == "全国" and country and job.country:
        if country == job.country:
            return "满足", "在允许远程办公的国家内"
        return "冲突", "远程办公国家不符"
    if job.remote_scope == "限城市" and city and job.remote_cities:
        if city in job.remote_cities:
            return "满足", "所在城市允许远程办公"
        return "冲突", "所在城市不在允许范围"
    return "待确认", "需核实远程范围或实际办公地"


if __name__ == "__main__":
    for job in [
        JobLocation("远程", "上海", remote_scope="全国", country="中国"),
        JobLocation("远程", "北京", remote_scope="限城市", remote_cities=("北京",)),
        JobLocation("远程", "深圳"),
        JobLocation("混合", "成都", ("成都",)),
    ]:
        print(job.company_city, job.mode, *check_location(job, country="中国", city="成都"))
