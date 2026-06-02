import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Dict, Any, Optional
from pathlib import Path

from .config import settings

logger = logging.getLogger(__name__)


class EmailService:
    def __init__(self):
        self.smtp_host = settings.smtp_host
        self.smtp_port = settings.smtp_port
        self.smtp_user = settings.smtp_user
        self.smtp_password = settings.smtp_password

    def send_email(
        self,
        to: List[str],
        subject: str,
        body: str,
        markdown_content: Optional[str] = None,
        attachments: Optional[List[Dict[str, Any]] = None
    ) -> bool:
        if not self.smtp_user or not self.smtp_password:
            logger.warning("SMTP credentials not configured, skipping email send")
            return False

        try:
            msg = MIMEMultipart("alternative")
            msg["From"] = self.smtp_user
            msg["To"] = ", ".join(to)
            msg["Subject"] = subject

            msg.attach(MIMEText(body, "plain", "utf-8"))

            if markdown_content:
                html_body = self._markdown_to_html(markdown_content)
                msg.attach(MIMEText(html_body, "html", "utf-8"))

            if attachments:
                for attachment in attachments:
                    part = MIMEBase("application", "octet-stream")
                    filename = attachment.get("filename", "attachment")
                    content = attachment.get("content", "")
                    part.set_payload(content)
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename= {filename}"
                    )
                    msg.attach(part)

            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)

            logger.info(f"Email sent successfully to: {to}")
            return True

        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return False

    def send_meeting_minutes(
        self,
        to: List[str],
        meeting_title: str,
        markdown_report: str,
        preview_url: str
    ) -> bool:
        subject = f"【策展会议纪要】{meeting_title}"

        body = f"""
尊敬的参会者：

附件是本次策展会议的布展方案纪要，包含：
- 展品排布方案
- 灯光配置建议
- 解说词修改建议
- 待办事项清单

您也可以通过以下链接查看展厅3D预览：
{preview_url}

如有任何问题，请随时联系。

此致
美术馆策展团队
"""

        attachments = [{
            "filename": f"策展会议纪要_{meeting_title}.md",
            "content": markdown_report
        }]

        return self.send_email(to, subject, body, markdown_report, attachments)

    def _markdown_to_html(self, markdown_text: str) -> str:
        try:
            import markdown
            html_content = markdown.markdown(
                markdown_text,
                extensions=["tables", "fenced_code"])
        except ImportError:
            html_content = f"<pre>{markdown_text}</pre>"

        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
        }}
        h1, h2, h3 {{
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }}
        table {{
            border-collapse: collapse;
            width: 100%;
            margin: 20px 0;
        }}
        th, td {{
            border: 1px solid #ddd;
            padding: 12px;
            text-align: left;
        }}
        th {{
            background-color: #f8f9fa;
        }}
        blockquote {{
            border-left: 4px solid #3498db;
            margin: 20px 0;
            padding: 10px 20px;
            background-color: #f8f9fa;
        }}
        a {{
            color: #3498db;
            text-decoration: none;
        }}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""


email_service = EmailService()
