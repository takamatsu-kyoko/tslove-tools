"""メッセージモジュール

メッセージページとメッセージに関連する機能を扱います
"""

import re
from datetime import datetime
from typing import Optional
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup  # type: ignore

from tslove.core.page import Page
from tslove.core.web import TsLoveWeb


class MessagePage(Page):
    """メッセージページの取得と操作を提供します"""

    MESSAGE_ACTION = 'page_h_message'
    LOCAL_MESSAGE_PATTERN = re.compile(r'^\./(?P<id>[0-9]+)\.html$')

    @classmethod
    def fetch_from_web(cls, message_id: str) -> 'MessagePage':
        """webからメッセージページを取得します

        :param message_id: message id
        """
        param = {
            'm': 'pc',
            'a': cls.MESSAGE_ACTION,
            'target_c_message_id': message_id,
        }

        html = TsLoveWeb.get_instance().get_page(param)
        page = cls()
        page.append(html)
        return page

    def __init__(self) -> None:
        super().__init__()
        self.__prev_message_id: Optional[str] = None
        self.__subject = ''
        self.__date: Optional[datetime] = None
        self.__member_id: Optional[str] = None
        self.__member_name = ''

    @property
    def subject(self) -> str:
        """メッセージの件名"""
        return self.__subject

    @property
    def date(self) -> Optional[datetime]:
        """メッセージの日付"""
        return self.__date

    @property
    def member_id(self) -> Optional[str]:
        """差出人または宛先のメンバーID"""
        return self.__member_id

    @property
    def member_name(self) -> str:
        """差出人または宛先の表示名"""
        return self.__member_name

    @property
    def prev_message_id(self) -> Optional[str]:
        """一つ前のメッセージID"""
        return self.__prev_message_id

    def _parse(self, soup: BeautifulSoup) -> None:
        """メッセージページをパースしてプロパティをセットします"""
        super()._parse(soup)

        detail = soup.find('div', class_='messageDetailBox')
        if detail:
            for row in detail.find_all('tr'):
                heading = row.find('th')
                value = heading.find_next_sibling('td') if heading else None
                if not heading or not value:
                    continue

                label = re.sub(r'\s+', '', heading.get_text())
                if label == '件名' and not self.__subject:
                    self.__subject = value.get_text(strip=True)
                elif label == '日付' and self.__date is None:
                    date_text = re.sub(r'\s+', '', value.get_text())
                    self.__date = datetime.strptime(date_text, '%Y年%m月%d日%H:%M')
                elif label in ('差出人', '宛先', '送信先') and not self.__member_name:
                    member_link = value.find('a', href=True)
                    if member_link:
                        self.__member_name = member_link.get_text(strip=True)
                        href = str(member_link['href']).lstrip('#')
                        query = parse_qs(urlparse(href).query)
                        member_ids = query.get('target_c_member_id')
                        if member_ids:
                            self.__member_id = member_ids[-1]

        if self.__prev_message_id is None:
            navigation = soup.find('div', class_='prevNextLinkLine')
            if not navigation:
                return
            previous = navigation.find('p', class_='prev')
            if not previous or not previous.a or not previous.a.has_attr('href'):
                return

            href = str(previous.a['href'])
            local_result = self.LOCAL_MESSAGE_PATTERN.match(href)
            if local_result:
                self.__prev_message_id = local_result.group('id')
                return

            query = parse_qs(urlparse(href).query)
            if query.get('a', [None])[-1] != self.MESSAGE_ACTION:
                return
            message_ids = query.get('target_c_message_id')
            if message_ids:
                self.__prev_message_id = message_ids[-1]
