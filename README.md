
# CNB图床插件

![访客数](https://count.getloli.com/get/@CNBUpload)

#### 插件介绍

该插件是GsCore早柚核心的CNB图床插件，用[cnb代码仓库](cnb.cool)进行图片上传存储

#### 插件安装

建议直接在GsCore网页控制台找到本插件直接进行安装

或选择
根目录gsuid_core下执行

```bash
git clone --depth=1 https://github.com/herijian1/CNBUpload.git ./gsuid_core/plugins/CNBUpload
```

#### 指令说明

| 指令 | 说明 |
|------|------|
| `corecnb图床帮助` | 查看帮助 |
| `corecnb图床状态` | 查看图床总览（仓库、累计上传、缓存命中、失败次数等） |
| `corecnb图床状态24小时` | 查看近24小时上传统计 |
| `corecnb图床状态7天` | 查看近7天上传统计 |
| `corecnb图床清理` | 手动清理过期图片 |


#### 使用说明

**1.注册[cnb代码仓库](cnb.cool)**

访问cnb并登录，登录完成点击右上角头像，点击个人设置找到访问令牌，添加访问令牌，到期时间设置永久有效，将给出的权限有读写的全选`读写` 没有读写的选`只读`，然后创建，复制得到的令牌，然后新建一个仓库，自定义组织名和仓库名，然后复制

**2.配置插件**

打开GsCore网页控制台，点到此插件配置
token填写你创建的访问令牌
url不用改
仓库填你创建的仓库，格式：组织名/仓库名
然后打开启用开关，自动清理建议打开，时间随意，不宜过长

**3.图片配置**

GsCore网页控制台侧边栏 管理核心-框架配置，右侧上方选发送图片配置，需要用哪个就把那个改成link_remote，载入插件应该会自动改，建议确认一下
再选图片上传配置，**一定**要打开启用图片转链接，上传方式选本地，下面服务地址建议填上

#### 特别鸣谢

此插件参考了
[风之迹@wind-trace-typ的Yunzai的cnb插件](https://gitee.com/wind-trace-typ/cnb-image-bed)
