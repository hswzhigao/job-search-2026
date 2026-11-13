# 网页版题库

把 `self-test/` 里的题目和讲解生成一个单文件网页，支持自测标记、进度统计和中文语音朗读。

- 在线版（私有）：https://claude.ai/artifact/5oGHnLnNrmdfPe7gTRiwoD
- 本地打开：直接用浏览器打开 `web/index.html`
- 工作方式评估：直接用浏览器打开 `web/work-fit.html`

## 改了题目之后重新生成

```bash
pip3 install markdown
python3 web/build.py
```

## 部署到自己的服务器

`index.html` 是纯静态单文件，放到 nginx 的任意目录即可，例如：

```nginx
location /prep/ {
    alias /var/www/prep/;
    auth_basic "private";                 # 建议加密码，题库里有个人信息
    auth_basic_user_file /etc/nginx/.htpasswd;
}
```

注意：自测标记保存在浏览器本地（localStorage），换浏览器或换设备不会同步。
语音朗读用的是浏览器自带的中文语音，Chrome、Edge、Safari 都支持，手机上也可以用。

## 工作方式评估页

`work-fit.html` 是独立静态单文件，用于评估「纯办公室研发 vs 写代码 + 见客户 / 出差」的适配度。数据保存在浏览器本地，换设备前用页面右上角的「导出数据」，在新设备再「导入数据」。
