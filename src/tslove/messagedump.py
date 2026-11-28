"""T's LOVEのメッセージを一括してダウンロードするプログラム"""

import argparse
import os
import re
import sys
import time
from dataclasses import dataclass
from typing import Optional, TypedDict
from urllib.parse import parse_qs, urlencode, urlparse

from bs4 import BeautifulSoup  # type: ignore

from tslove.core.exception import WebAccessError
from tslove.core.message import MessagePage
from tslove.core.page import Page
from tslove.dumpapp import DumpApp


class OutputPath(TypedDict):
    """ダンプの出力先"""

    base: str
    stylesheet: str
    image: str
    script: str
    tools: str


@dataclass
class Config:
    """コンフィグ"""

    output_path: OutputPath
    echo_password: bool
    show_session_id: bool
    php_session_id: Optional[str] = None


class MessageDumpApp(DumpApp):
    """messagedump のアプリケーションクラス"""

    INTERVAL_SHORT = 10
    INTERVAL_LONG = 20
    INTERVAL_CHANGE_TIMING = 5
    LIST_ACTION = 'page_h_message_box'
    MESSAGE_ID_KEY = 'target_c_message_id'
    MESSAGE_ID_PATTERN = re.compile(r'\./\?m=pc&a=page_h_message&target_c_message_id=(?P<id>[0-9]+)')

    def __init__(self) -> None:
        super().__init__()
        self._config = self._setup_config()

    @staticmethod
    def _setup_config() -> Config:
        parser = argparse.ArgumentParser()
        parser.add_argument(
            '-o', '--output', help='destination to dump. (default ./messages)', metavar='<PATH>', default='./messages'
        )
        parser.add_argument('--echo-password', help='display password on screen(DANGER)', action='store_true')
        parser.add_argument('--show-session-id', help='for debug', action='store_true')
        args = parser.parse_args()
        base = os.path.join(args.output)
        return Config(
            output_path={
                'base': base,
                'stylesheet': os.path.join(base, 'stylesheet'),
                'image': os.path.join(base, 'images'),
                'script': os.path.join(base, 'scripts'),
                'tools': os.path.join(base, 'tslove-tools'),
            },
            echo_password=args.echo_password,
            show_session_id=args.show_session_id,
        )

    @staticmethod
    def _query(href: str) -> dict:
        """リンクURLからクエリを取り出します"""
        return {key: values[-1] for key, values in parse_qs(urlparse(href).query).items()}

    @classmethod
    def _message_href(cls, href: str) -> bool:
        query = cls._query(href)
        return query.get('a') == MessagePage.MESSAGE_ACTION and cls.MESSAGE_ID_KEY in query

    def _first_message_id(self, box: str) -> Optional[str]:
        """指定されたボックスから最新メッセージIDを取得します"""
        page = Page.fetch_from_web(self.LIST_ACTION, param={'box': box})
        soup = BeautifulSoup(page[0], 'html.parser')
        for link in soup.find_all('a', href=True):
            href = link['href']
            if self._message_href(href):
                return self._query(href)[self.MESSAGE_ID_KEY]
        return None

    def _fix_app_links(self, soup: BeautifulSoup) -> None:
        """メッセージリストとメッセージ詳細へのリンクをローカルに合わせます"""
        message_list_links = soup.find_all('a', href=re.compile(r'^(\./)?\?m=pc&a=page_h_message_box.*'))
        for anchor in message_list_links:
            box = self._query(anchor['href']).get('box')
            anchor['href'] = './index.html' + ('?' + urlencode({'box': box}) if box else '')
            anchor.attrs.pop('rel', None)
            anchor.attrs.pop('target', None)

        message_links = soup.find_all('a', href=re.compile(r'^(\./)?\?m=pc&a=page_h_message&.*'))
        for anchor in message_links:
            result = self.MESSAGE_ID_PATTERN.match(anchor['href'])
            anchor['href'] = './{}.html'.format(result.group('id')) if result else '#'
            anchor.attrs.pop('rel', None)
            anchor.attrs.pop('target', None)

    def _dump_all(self) -> None:
        """受信箱と送信箱のメッセージをそれぞれ巡回して保存します"""
        total = 0
        interval = 0  # 初回のダンプではインターバルを取らない
        without_retry = 0
        for box in ('inbox', 'outbox'):
            try:
                message_id = self._first_message_id(box)
                processed = set()

                while message_id:
                    if message_id in processed:
                        print('Message navigation loop detected at id {}.'.format(message_id))
                        break
                    processed.add(message_id)

                    filename = os.path.join(self._config.output_path['base'], '{}.html'.format(message_id))
                    if os.path.exists(filename):
                        with open(filename, 'r', encoding='utf-8') as file:
                            message_page = MessagePage()
                            message_page.append(file.read())
                        source = 'local'
                    else:
                        time.sleep(interval)
                        if interval < self.INTERVAL_SHORT:
                            interval = self.INTERVAL_LONG

                        retry_count = self._web.total_retries
                        message_page = MessagePage.fetch_from_web(message_id)
                        source = 'remote'

                        if self._web.total_retries == retry_count:
                            without_retry += 1
                        else:
                            without_retry = 0

                        if interval != self.INTERVAL_SHORT and without_retry > self.INTERVAL_CHANGE_TIMING:
                            print('Interval changes to {} sec.'.format(self.INTERVAL_SHORT))
                            interval = self.INTERVAL_SHORT
                        if interval != self.INTERVAL_LONG and without_retry <= self.INTERVAL_CHANGE_TIMING:
                            print('Interval changes to {} sec.'.format(self.INTERVAL_LONG))
                            interval = self.INTERVAL_LONG

                        self._save_page(message_page, filename)

                    print('message id {} processed. ({})'.format(message_id, source))
                    total += 1
                    message_id = message_page.prev_message_id
            except KeyboardInterrupt:
                print('abort loop.')
                break
        print('done. Total {} messages.'.format(total))

    def run(self) -> int:
        """アプリケーション処理本体"""
        print('messagedump copyright (c) 2026\n')
        if not self._login():
            print('\nLogin failed.')
            return 1

        print('\nLogin success.')
        try:
            self._prepare_directories()
            self._dump_stylesheet()
            self._dump_all()
        except (WebAccessError, OSError, ValueError, StopIteration) as err:
            print('Can not dump messages. {}'.format(err))
            return 1
        return 0


def main() -> None:
    """エントリポイント"""
    sys.exit(MessageDumpApp().run())


if __name__ == '__main__':
    main()
