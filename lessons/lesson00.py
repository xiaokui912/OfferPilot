"""明天从这里开始。先猜输出，再运行，最后自己改一个词。"""

skills = ["C++", "Linux", "Python"]

# 第一遍先只看这两行。skill 是你给“这一轮拿到的一个词”起的名字。
for skill in skills:
    print(skill.lower())

# lower() 返回一个新字符串。看看原列表有没有变。
print("原列表", skills)

# 把刚才打印的结果收集起来，给后面的匹配使用。
normalized = []
for skill in skills:
    normalized.append(skill.lower())

# 岗位里写的是小写 python。两边都转小写后才能直接比较。
for requirement in ["python", "git"]:
    if requirement in normalized:
        print("简历提及", requirement)
    else:
        print("简历未提及", requirement)

# 练习：在第 3 行补一个 "Git"，先猜最后一行，再重新运行。
