"""
Heavily assisted by and modified from code found from an unknown source on Telegram
with the following credit:
 * @Author: passby
 * @Date: 2020-07-23 00:16:29 
"""
import base64
import binascii
import datetime
import hashlib
import json
import logging
import os
import re
import socket
import pickle

from .exceptions import ProcessError
from contextlib import suppress

from base64 import b64decode
from Crypto.Cipher import AES
from passlib.hash import md5_crypt

logger = logging.getLogger(__name__)


"""
    Create a WhatsminerAccessToken for each ASIC you want to control and then pass the
    token to the WhatsminerAPI classmethods.

    Basic flow:

    token1 = WhatsminerAccessToken(ip_address="1.2.3.4", admin_password="xxxx")
    token2 = WhatsminerAccessToken(ip_address="1.2.3.5", admin_password="xxxx")

    # Read-only checks
    WhatsminerAPI.get_read_only_info(token1, "status")
    WhatsminerAPI.get_read_only_info(token2, "status")

    # Writeable API
    WhatsminerAPI.exec_command(token1, "power_off", additional_params={"respbefore": "true"})
"""


class WhatsminerAccessToken:
    """ Reusable token to access and/or control a single Whatsminer ASIC.
        Token will renew itself as needed if it expires.
    """
    def __init__(self, ip_address: str, port: int = 4028, admin_password: str = None):
        # Create a read-only access token with just ip_address.
        # Create a read and write access token with ip_address and admin_password
        self.created = datetime.datetime.now()
        self.ip_address = ip_address
        self.port = port
        self._admin_password = admin_password

        if self._admin_password:
            self._initialize_write_access()

    def _wipe_cache(self):
        os.remove(f"token_{self.ip_address}_{self.port}.pickle")

    def _initialize_write_access(self, password: str | None = None):
        """
        Encryption algorithm:
        Ciphertext = aes256(plaintext)，ECB mode
        Encode text = base64(ciphertext)

        (1)api_cmd = token,$sign|api_str    # api_str is API command plaintext
        (2)enc_str = aes256(api_cmd, $key)  # ECB mode
        (3)tran_str = base64(enc_str)

        Final assembly: enc|base64(aes256("token,sign|set_led|auto", $aeskey))
        """
        if self._admin_password is None:
            raise ValueError("No password set in token")
        try:
            with open(f"token_{self.ip_address}_{self.port}.pickle", "rb") as f:
                data = pickle.load(f)
                token_info = data["token_info"]
            
                created = datetime.datetime.strptime(data["created"], "%Y-%m-%d_%H-%M-%S")

            if datetime.datetime.now() - created > datetime.timedelta(minutes=30):
                token_info = None

        except Exception as e:
            token_info = None

        if not token_info:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.connect((self.ip_address, self.port))
                s.sendall('{"cmd": "get_token"}'.encode('utf-8'))
                data = recv_all(s, 4000)

            token_info = json.loads(data)["Msg"]
        
        if token_info == "over max connect":
            raise Exception(data)
        else:
            dump_dict = {"token_info": token_info, "created": datetime.datetime.now().strftime("%Y-%m-%d_%H-%M-%S")}
            
            with open(f"token_{self.ip_address}_{self.port}.pickle", "wb") as f:
                pickle.dump(dump_dict, f)

        # Make the encrypted key from the admin password and the salt
        pwd = crypt(self._admin_password, "$1$" + token_info["salt"] + '$')
        pwd = pwd.split('$')
        key = pwd[3]

        # Make the aeskey from the key computed above and prep the AES cipher
        aeskey = hashlib.sha256(key.encode()).hexdigest()
        aeskey = binascii.unhexlify(aeskey.encode())
        self.cipher = AES.new(aeskey, AES.MODE_ECB)

        # Make the 'sign' that is passed in as 'token'
        tmp = crypt(pwd[3] + token_info["time"], "$1$" + token_info["newsalt"] + '$')
        tmp = tmp.split('$')
        self.sign = tmp[3]

        self.created = datetime.datetime.now()

    def enable_write_access(self, admin_password: str):
        self._admin_password = admin_password
        self._initialize_write_access()

    def has_write_access(self):
        """ Checks write access and refreshes token, if necessary. """
        if not self._admin_password:
            return False

        if (datetime.datetime.now() - self.created).total_seconds() > 30 * 60:
            # writeable token has expired; reinitialize
            self._initialize_write_access(self._admin_password)

        return True


class WhatsminerAPI:
    """ Stateless classmethod-only read/write API calls. Use a WhatsminerAccessToken
        instance for each ASIC you want to access.
    """

    @classmethod
    def get_read_only_info(self, access_token: WhatsminerAccessToken, cmd: str, additional_params: dict = None):
        """ Send READ-ONLY API command.

            e.g. WhatsminerAPI.get_read_only_info(access_token, cmd="summary")

            Returns: json response
        """
        json_cmd = {"cmd": cmd}
        if additional_params:
            json_cmd.update(additional_params)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((access_token.ip_address, access_token.port))
            s.send(json.dumps(json_cmd).encode('utf-8'))
            data = recv_all(s, 4000)

        try:
            return json.loads(data.decode())
        except Exception as e:
            logging.exception("Error calling read-only endpoint")
            try:
                logging.error(data.decode())
            except:
                pass

            raise e

    @classmethod
    def exec_command(
            cls,
            access_token: WhatsminerAccessToken,
            cmd: str,
            additional_params: dict = None,
            keep_alive: bool = False,
            _retry_count: int = 0  # внутренний параметр для отслеживания попыток
    ):
        """Send WRITEABLE API command.

        e.g. WhatsminerAPI.exec_command(access_token, cmd="power_off", additional_params={"respbefore": "true"})

        Returns: json response
        """
        max_retries = 3
        if _retry_count >= max_retries:
            raise ProcessError(999, f"Max retries ({max_retries}) exceeded for command '{cmd}'")

        if not access_token.has_write_access():
            raise ProcessError(23, "Write access not available — no admin password set")

        # Assemble the plaintext json
        json_cmd = {"cmd": cmd, "token": access_token.sign}
        if additional_params:
            json_cmd.update(additional_params)
        api_cmd = json.dumps(json_cmd)

        # Encrypt it and assemble the transport json
        enc_str = str(
            base64.encodebytes(
                access_token.cipher.encrypt(add_to_16(api_cmd))
            ),
            encoding='utf8'
        ).replace('\n', '')
        data_enc = {'enc': 1}
        data_enc['data'] = enc_str
        api_packet_str = json.dumps(data_enc)

        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.connect((access_token.ip_address, access_token.port))
            s.send(api_packet_str.encode())

            # Wait for the first response
            data = recv_all(s, 4000)

            if keep_alive:
                s.settimeout(10)
                with suppress(socket.timeout):
                    data += recv_all(s, 4000)

        # Try to parse outer JSON
        try:
            json_response = json.loads(data.decode(errors='ignore'))
        except Exception as e:
            logger.exception("Failed to parse outer JSON response")
            logger.error(f"Raw response: {data}")
            raise e

        # Handle unencrypted error (rare, but possible)
        if "STATUS" in json_response and json_response["STATUS"] == "E":
            logger.error(f"Unencrypted error from ASIC: {json_response.get('Msg', 'Unknown')}")
            if access_token._admin_password and json_response.get("Code") == 23:
                raise ProcessError(24, json_response.get("Msg", "Token error"))

        # Attempt decryption
        try:
            if "enc" not in json_response:
                raise ValueError("No 'enc' field in response — expected encrypted reply")

            resp_ciphertext = b64decode(json_response["enc"])
            resp_plaintext = access_token.cipher.decrypt(resp_ciphertext).decode().split("\x00")[0]
            resp = json.loads(resp_plaintext)

        except (KeyError, ValueError, binascii.Error, UnicodeDecodeError, json.JSONDecodeError) as decrypt_err:
            # Decryption failed → likely due to stale token (e.g., ASIC rebooted)
            logger.warning(f"Decryption failed (attempt {_retry_count + 1}/{max_retries}): {decrypt_err}")
            logger.debug(f"Raw response causing failure: {data}")

            # Wipe cached token and reinitialize
            with suppress(FileNotFoundError):
                access_token._wipe_cache()
            access_token._initialize_write_access()

            # Retry with fresh token
            return cls.exec_command(
                access_token,
                cmd,
                additional_params,
                keep_alive,
                _retry_count=_retry_count + 1
            )

        # Handle decrypted error codes
        if "STATUS" in resp and resp["STATUS"] == "E":
            code = resp.get("Code")
            msg = resp.get("Msg", "Unknown error")

            if code == 135:
                # Token expired or invalid — retry once more
                logger.warning("Received Code 135 (token error) — retrying with new token")
                with suppress(FileNotFoundError):
                    access_token._wipe_cache()
                access_token._initialize_write_access()
                return cls.exec_command(
                    access_token,
                    cmd,
                    additional_params,
                    keep_alive,
                    _retry_count=_retry_count + 1
                )

            raise ProcessError(code, msg)

        return resp


# ================================ misc helpers ================================
def crypt(word, salt):
    standard_salt = re.compile(r'\s*\$(\d+)\$([\w\./]*)\$')
    match = standard_salt.match(salt)
    if not match:
        raise ValueError("salt format is not correct")
    extra_str = match.group(2)
    result = md5_crypt.hash(word, salt=extra_str)
    return result


# Adapted from: https://stackoverflow.com/a/17668009
def recv_all(sock, n):
    # Helper function to recv n bytes
    buff_size = 4096  # 4 KiB
    data = b''
    while True:
        part = sock.recv(buff_size)
        data += part
        if len(part) < buff_size:
            # either 0 or end of data
            break
    return data


def add_to_16(s):
    while len(s) % 16 != 0:
        s += '\0'
    return str.encode(s)  # return bytes
