import threading
import time
import random
from zlapi import ZaloAPI, ThreadType, Message
from zlapi.models import Mention, MultiMention, MessageStyle, MultiMsgStyle

COLOR_LIST = ["#DB342E", "#15A85F", "#F27806", "#F7B503", "#FFFFFF", "#000000"]

class UserCache:
    def __init__(self):
        self._cache = {}
        self._lock = threading.Lock()

    def get_name(self, client, uid):
        with self._lock:
            if uid in self._cache:
                return self._cache[uid]
        try:
            uinfo = client.fetchUserInfo(uid)
            name = uinfo.changed_profiles.get(uid, {}).get("displayName", uid)
        except Exception:
            name = uid
        with self._lock:
            self._cache[uid] = name
        return name

USER_CACHE = UserCache()

class TreongonTextBot(ZaloAPI):
    def __init__(self, api_key, secret_key, imei, session_cookies,
                 delay=5, message_text="", ttl=None):
        super().__init__(api_key, secret_key, imei, session_cookies)
        self.delay = delay
        self.message_text = message_text
        self.ttl = int(ttl) if ttl else None
        self.running_flag = threading.Event()
        self.running_flag.set()
        self.font_size = 40
        self.color_mode = "y"

    def spam_messages(self, thread_id, thread_type, stop_event, task_name="?", log_cb=None):
        while self.running_flag.is_set() and not stop_event.is_set():
            try:
                if self.message_text:
                    lines = self.message_text.strip().splitlines()
                    styles, formatted_text, offset = [], "", 0
                    chosen = random.choice(COLOR_LIST) if self.color_mode == "n" else None
                    for line in lines:
                        color = random.choice(COLOR_LIST) if self.color_mode == "y" else chosen
                        lt = line + "\n"
                        formatted_text += lt
                        styles.append(MessageStyle(offset=offset, length=len(lt),
                                                   style="color", color=color, auto_format=False))
                        styles.append(MessageStyle(offset=offset, length=len(lt),
                                                   style="font", size=str(self.font_size),
                                                   auto_format=False))
                        offset += len(lt)
                    
                    # Sử dụng ThreadType.GROUP chuẩn Enum
                    self.send(Message(text=formatted_text, style=MultiMsgStyle(styles)),
                              thread_id=thread_id, thread_type=ThreadType.GROUP,
                              ttl=ttl if ttl else self.ttl)
                if log_cb:
                    log_cb(f"✓ {task_name} → {thread_id}")
            except Exception as e:
                if log_cb:
                    log_cb(f"✗ {task_name} lỗi: {str(e)}")
                # Tránh lặp log liên tục nếu có lỗi mạng, nghỉ một nhịp
                time.sleep(self.delay)
            
            # Chờ có thể ngắt ngay lập tức nếu stop_event được set
            for _ in range(int(self.delay * 10)):
                if stop_event.is_set() or not self.running_flag.is_set():
                    break
                time.sleep(0.1)


class TagClient(ZaloAPI):
    def __init__(self, imei=None, session_cookies=None, label=None):
        super().__init__("dummy_api_key", "dummy_secret_key", imei, session_cookies)
        self.label = label or "NoLabel"
        self.running = threading.Event()
        self.running_flag = self.running
        self.running.clear()

    def fetch_groups(self):
        try:
            all_groups = self.fetchAllGroups()
            out = []
            for gid in all_groups.gridVerMap.keys():
                ginfo = super().fetchGroupInfo(gid)
                gname = ginfo.gridInfoMap.get(gid, {}).get("name", f"Group_{gid}")
                out.append({"id": gid, "name": gname})
            return out
        except Exception:
            return []

    def fetch_group_members(self, group_id):
        try:
            ginfo = super().fetchGroupInfo(group_id)
            mem_ver_list = ginfo.gridInfoMap.get(group_id, {}).get("memVerList", [])
            member_ids = [m.split("_")[0] for m in mem_ver_list]
            return [{"id": uid, "name": USER_CACHE.get_name(self, uid)} for uid in member_ids]
        except Exception:
            return []

    def _build_mention_msg(self, message_text, user_ids):
        mentions = []
        formatted = (message_text or "").rstrip() + " "
        for uid in user_ids:
            name = USER_CACHE.get_name(self, uid)
            tag = f"@{name}"
            offset = len(formatted)
            formatted += tag + " "
            mentions.append(Mention(uid=uid, length=len(tag), offset=offset, auto_format=False))
        return formatted, (MultiMention(mentions) if mentions else None)

    def send_tag_message(self, thread_id, message_text, user_ids,
                         batch_size=10, delay_between_batch=0.5):
        if not user_ids:
            self.send(Message(text=message_text),
                      thread_id=thread_id, thread_type=ThreadType.GROUP)
            return
        for i in range(0, len(user_ids), batch_size):
            batch = user_ids[i:i + batch_size]
            formatted, multi = self._build_mention_msg(message_text, batch)
            self.send(Message(text=formatted, mention=multi),
                      thread_id=thread_id, thread_type=ThreadType.GROUP)
            time.sleep(delay_between_batch)

    def send_all_message(self, thread_id, message_text):
        tag = "@All"
        formatted = (message_text or "").rstrip() + " " + tag
        offset = len(formatted) - len(tag)
        mention = Mention(uid="-1", length=len(tag), offset=offset, auto_format=False)
        self.send(Message(text=formatted, mention=MultiMention([mention])),
                  thread_id=thread_id, thread_type=ThreadType.GROUP)

    def _make_style(self, text, size=100):
        color = random.choice(COLOR_LIST)
        try:
            return MultiMsgStyle([
                MessageStyle(offset=0, length=len(text), style="color",
                             color=color, auto_format=False),
                MessageStyle(offset=0, length=len(text), style="font",
                             size=str(size), auto_format=False),
            ])
        except Exception:
            return None

    def send_tag_message_colored(self, thread_id, message_text, user_ids,
                                 batch_size=10, delay_between_batch=0.5):
        if not user_ids:
            self.send(Message(text=message_text, style=self._make_style(message_text)),
                      thread_id=thread_id, thread_type=ThreadType.GROUP)
            return
        for i in range(0, len(user_ids), batch_size):
            batch = user_ids[i:i + batch_size]
            formatted, multi = self._build_mention_msg(message_text, batch)
            self.send(Message(text=formatted, mention=multi,
                              style=self._make_style(formatted)),
                      thread_id=thread_id, thread_type=ThreadType.GROUP)
            time.sleep(delay_between_batch)

    def send_all_message_colored(self, thread_id, message_text):
        tag = "@All"
        formatted = (message_text or "").rstrip() + " " + tag
        offset = len(formatted) - len(tag)
        mention = Mention(uid="-1", length=len(tag), offset=offset, auto_format=False)
        self.send(Message(text=formatted, mention=MultiMention([mention]),
                          style=self._make_style(formatted)),
                  thread_id=thread_id, thread_type=ThreadType.GROUP)

    def loop_send_from_file(self, thread_id, filename, delay, users,
                            stop_event, task_name="?", log_cb=None):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
            if not lines:
                return
        except Exception:
            return
        self.running.set()
        while self.running.is_set() and not stop_event.is_set():
            for line in lines:
                if not self.running.is_set() or stop_event.is_set():
                    break
                try:
                    if users == ["@all"]:
                        self.send_all_message(thread_id, line)
                    else:
                        self.send_tag_message(thread_id, line, users)
                    if log_cb:
                        log_cb(f"✓ {task_name} → {thread_id}")
                except Exception as e:
                    if log_cb:
                        log_cb(f"✗ {task_name} lỗi: {str(e)}")
                
                # Chờ có thể ngắt ngay lập tức
                for _ in range(int(delay * 10)):
                    if stop_event.is_set():
                        break
                    time.sleep(0.1)

    def loop_send_from_file_colored(self, thread_id, filename, delay, users,
                                    stop_event, task_name="?", log_cb=None):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                lines = [ln.strip() for ln in f if ln.strip()]
            if not lines:
                return
        except Exception:
            return
        self.running.set()
        while self.running.is_set() and not stop_event.is_set():
            for line in lines:
                if not self.running.is_set() or stop_event.is_set():
                    break
                try:
                    if users == ["@all"]:
                        self.send_all_message_colored(thread_id, line)
                    else:
                        self.send_tag_message_colored(thread_id, line, users)
                    if log_cb:
                        log_cb(f"🌈 {task_name} → {thread_id}")
                except Exception as e:
                    if log_cb:
                        log_cb(f"✗ {task_name} lỗi: {str(e)}")
                
                for _ in range(int(delay * 10)):
                    if stop_event.is_set():
                        break
                    time.sleep(0.1)