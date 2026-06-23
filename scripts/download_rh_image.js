/**
 * download_rh_image.js
 * 下载 RunningHub 图片，支持 301 重定向和 Referer header
 * 用法: node download_rh_image.js <URL> [OUTPUT_PATH]
 */
const https = require('https');
const http = require('http');
const fs = require('fs');
const path = require('path');
const { URL } = require('url');

const imgUrl = process.argv[2];
const outputPath = process.argv[3] || path.join(process.env.USERPROFILE || 'C:\\Users\\Administrator', 'Downloads', 'rh_output.png');

if (!imgUrl) {
  console.error('Usage: node download_rh_image.js <URL> [OUTPUT_PATH]');
  process.exit(1);
}

const parsedUrl = new URL(imgUrl);
const protocol = parsedUrl.protocol === 'https:' ? https : http;

const options = {
  headers: {
    'Referer': 'https://www.runninghub.cn/',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
  }
};

function download(url, redirectCount = 0) {
  if (redirectCount > 10) {
    console.error('Too many redirects');
    process.exit(1);
  }

  protocol.get(url, options, (res) => {
    if (res.statusCode === 301 || res.statusCode === 302) {
      const location = res.headers.location;
      console.log('Redirect to:', location);
      download(location, redirectCount + 1);
      return;
    }

    const dir = path.dirname(outputPath);
    if (!fs.existsSync(dir)) {
      fs.mkdirSync(dir, { recursive: true });
    }

    const ws = fs.createWriteStream(outputPath);
    res.pipe(ws);
    ws.on('finish', () => {
      const stats = fs.statSync(outputPath);
      console.log('saved:', outputPath);
      console.log('size:', stats.size, 'bytes');
    });
  }).on('error', (e) => {
    console.error('download error:', e.message);
    process.exit(1);
  });
}

download(imgUrl);
