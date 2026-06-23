/**
 * send_email.js
 * 用 nodemailer 发邮件，支持附件
 * 用法: node send_email.js [TO_EMAIL] [SUBJECT] [ATTACHMENT_PATH]
 * 
 * 环境变量:
 *   SMTP_HOST - SMTP服务器 (默认 smtp.163.com)
 *   SMTP_PORT - SMTP端口 (默认 465)
 *   SMTP_USER - SMTP用户名
 *   SMTP_PASS - SMTP授权码
 *   EMAIL_FROM - 发件人地址
 */
const nodemailer = require('nodemailer');
const fs = require('fs');
const path = require('path');

const toEmail = process.argv[2] || process.env.EMAIL_TO || 'user@example.com';
const subject = process.argv[3] || 'Generated Video';
const attachPath = process.argv[4];

const smtp = {
  host: process.env.SMTP_HOST || 'smtp.163.com',
  port: parseInt(process.env.SMTP_PORT || '465', 10),
  secure: true,
  auth: {
    user: process.env.SMTP_USER || '',
    pass: process.env.SMTP_PASS || ''
  }
};

if (!smtp.auth.user || !smtp.auth.pass) {
  console.error('Error: SMTP_USER and SMTP_PASS env vars are required');
  process.exit(1);
}

const transporter = nodemailer.createTransport(smtp);

const mailOptions = {
  from: `"QClaw" <${smtp.auth.user}>`,
  to: toEmail,
  subject: subject,
  html: '<p>Generated video from RunningHub workflow</p>'
};

if (attachPath) {
  if (!fs.existsSync(attachPath)) {
    console.error('File not found:', attachPath);
    process.exit(1);
  }
  mailOptions.attachments = [{
    filename: path.basename(attachPath),
    path: attachPath
  }];
}

transporter.sendMail(mailOptions, (err, info) => {
  if (err) {
    console.error('send error:', err.message);
    process.exit(1);
  }
  console.log('ok - messageId:', info.messageId);
});
