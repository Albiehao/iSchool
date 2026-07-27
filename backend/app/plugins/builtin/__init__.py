"""内置插件包

框架启动时会自动导入本包下的所有模块（见 ``registry.discover_builtin``），
以模块顶层的 ``@register_plugin`` 装饰器完成注册。

新增内置插件：在本目录下新建 ``xxx_plugin.py``，实现 CoursePlugin 并装饰即可，
无需改动任何其他代码。
"""
