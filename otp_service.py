import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import random
from datetime import datetime, timedelta
import sqlite3
import os
import hashlib
import logging
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class OTPService:
    def __init__(self, db_path="users.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Initializes the password_resets table for temporarily storing OTPs."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute('''CREATE TABLE IF NOT EXISTS password_resets (
                        email TEXT PRIMARY KEY,
                        otp TEXT,
                        expiry DATETIME
                    )''')
        conn.commit()
        conn.close()

    def _cleanup_expired_otps(self):
        """Opportunistically cleans up any expired OTPs from the database."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        c.execute("DELETE FROM password_resets WHERE expiry < ?", (current_time,))
        deleted_count = c.rowcount
        conn.commit()
        conn.close()
        if deleted_count > 0:
            logger.info(f"Garbage collection complete: Removed {deleted_count} expired OTP records.")

    def generate_and_store_otp(self, email: str, expiry_minutes: int = 10) -> str:
        """Generates a 6-digit OTP and stores it securely with an expiry timestamp."""
        # Trigger event-driven cleanup of old records before generating a new one
        self._cleanup_expired_otps()
        
        logger.info(f"Generating new OTP for user: {email}")
        otp = str(random.randint(100000, 999999))
        expiry = datetime.now() + timedelta(minutes=expiry_minutes)
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO password_resets (email, otp, expiry) VALUES (?, ?, ?)", 
                  (email, otp, expiry.strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
        return otp

    def send_otp_email(self, receiver_email: str, otp: str) -> tuple[bool, str]:
        """Dispatches the OTP to the user's email using SMTP credentials."""
        smtp_server = os.getenv("SMTP_SERVER", "smtp.gmail.com")
        smtp_port = int(os.getenv("SMTP_PORT", 587))
        smtp_user = os.getenv("SMTP_USER")
        smtp_pwd = os.getenv("SMTP_PASSWORD")
        
        if not smtp_user or not smtp_pwd:
            logger.warning(f"DEV MODE: SMTP credentials missing. Simulating email to {receiver_email}. OTP is: {otp}")
            return True, f"DEV MODE: Email simulated. Your test OTP is: {otp}"

        msg = MIMEMultipart()
        msg['From'] = smtp_user
        msg['To'] = receiver_email
        msg['Subject'] = "Alethelyte: Your Password Reset OTP"
        
        body = f"Hello,\n\nYour One-Time Password (OTP) for resetting your password is: {otp}\n\nThis OTP is valid for 10 minutes.\n\nIf you did not request this, please ignore this email."
        msg.attach(MIMEText(body, 'plain'))
        
        try:
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(smtp_user, smtp_pwd)
            server.sendmail(smtp_user, receiver_email, msg.as_string())
            server.quit()
            logger.info(f"Successfully dispatched OTP email to: {receiver_email}")
            return True, "OTP sent successfully."
        except Exception as e:
            logger.error(f"Failed to send OTP email to {receiver_email}. Error: {str(e)}")
            return False, f"Failed to send email: {str(e)}"

    def verify_otp(self, email: str, entered_otp: str) -> tuple[bool, str]:
        """Verifies if the provided OTP matches the stored OTP and hasn't expired."""
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("SELECT otp, expiry FROM password_resets WHERE email=?", (email,))
        row = c.fetchone()
        conn.close()
        
        if row:
            db_otp, expiry_str = row
            expiry_dt = datetime.strptime(expiry_str, "%Y-%m-%d %H:%M:%S")
            if datetime.now() > expiry_dt:
                logger.warning(f"OTP verification failed: Expired for user: {email}")
                return False, "OTP has expired. Please request a new one."
            if entered_otp == db_otp:
                logger.info(f"OTP successfully verified for user: {email}")
                return True, "OTP verified successfully."
            logger.warning(f"OTP verification failed: Invalid code for user: {email}")
            return False, "Invalid OTP."
        logger.warning(f"OTP verification failed: No pending request found for user: {email}")
        return False, "No OTP request found for this email."
        
    def reset_password(self, email: str, new_password_plaintext: str) -> tuple[bool, str]:
        """Hashes the new password, updates the user's record, and clears the OTP."""
        hashed_pwd = hashlib.sha256(new_password_plaintext.encode()).hexdigest()
        
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        
        # Ensure user actually exists in the main table before updating
        c.execute("SELECT id FROM users_v2 WHERE email=?", (email,))
        if not c.fetchone():
            conn.close()
            logger.error(f"Password reset failed: User {email} does not exist.")
            return False, "User does not exist in the system."
            
        c.execute("UPDATE users_v2 SET password=? WHERE email=?", (hashed_pwd, email))
        
        # Clear the OTP since it's been used
        c.execute("DELETE FROM password_resets WHERE email=?", (email,))
        conn.commit()
        conn.close()
        
        logger.info(f"Password successfully reset for user: {email}")
        return True, "Password reset successfully."
