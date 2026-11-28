"""T's LOVEのメッセージを一括してダウンロードするプログラム"""

import argparse
import os
import sys
import time
from dataclasses import dataclass
from typing import Optional, TypedDict
from urllib.parse import parse_qs, urlparse

from bs4 import BeautifulSoup  # type: ignore

from tslove.core.page import Page
from tslove.core.exception import WebAccessError
from tslove.dumpapp import DumpApp


class OutputPath(TypedDict):
    """ダンプの出力先"""

    base: str


@dataclass
class Config:
    """コンフィグ"""

    output_path: OutputPath
    echo_password: bool
    show_session_id: bool
    php_session_id: Optional[str] = None


class MessageDumpApp(DumpApp):
    """messagedump のアプリケーションクラス"""

    INTERVAL = 10
    LIST_ACTION = 'page_h_message_box'
    MESSAGE_ACTION = 'page_h_message'
    MESSAGE_ID_KEY = 'target_c_message_id'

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
        return Config(
            output_path={'base': os.path.join(args.output)},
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
        return query.get('a') == cls.MESSAGE_ACTION and cls.MESSAGE_ID_KEY in query

    def _first_message_params(self) -> dict:
        """受信箱から最新メッセージの詳細パラメータを取得します"""
        page = Page.fetch_from_web(self.LIST_ACTION, param={'box': 'inbox'})
        soup = BeautifulSoup(page[0], 'html.parser')
        for link in soup.find_all('a', href=True):
            href = link['href']
            if self._message_href(href):
                params = self._query(href)
                params.pop('a')
                return params
        raise ValueError('Message link not found in inbox.')

    def _previous_message_params(self, soup: BeautifulSoup) -> Optional[dict]:
        """メッセージ詳細の「前を表示」リンクを取得します"""
        navigation = soup.find('div', class_='prevNextLinkLine')
        if navigation:
            previous = navigation.find('p', class_='prev')
            if previous and previous.a and self._message_href(previous.a.get('href', '')):
                params = self._query(previous.a['href'])
                params.pop('a')
                return params
        return None

    def _dump_all(self) -> int:
        """最新メッセージから「前を表示」リンクをたどって保存します"""
        os.makedirs(self._config.output_path['base'], exist_ok=True)
        params: Optional[dict] = self._first_message_params()
        processed = set()
        count = 0

        while params:
            message_id = params[self.MESSAGE_ID_KEY]
            if message_id in processed:
                print('Message navigation loop detected at id {}.'.format(message_id))
                break
            processed.add(message_id)

            filename = os.path.join(self._config.output_path['base'], '{}.html'.format(message_id))
            if os.path.exists(filename):
                with open(filename, 'r', encoding='utf-8') as file:
                    soup = BeautifulSoup(file.read(), 'html.parser')
                source = 'local'
            else:
                page = Page.fetch_from_web(self.MESSAGE_ACTION, param=params)
                soup = BeautifulSoup(page[0], 'html.parser')
                with open(filename, 'w', encoding='utf-8') as file:
                    file.write(soup.prettify(formatter='html'))
                source = 'remote'
                time.sleep(self.INTERVAL)

            previous = self._previous_message_params(soup)
            print('message id {} processed. ({})'.format(message_id, source))
            count += 1
            params = previous

        return count

    def run(self) -> int:
        """アプリケーション処理本体"""
        print('messagedump copyright (c) 2026\n')
        if not self._login():
            print('\nLogin failed.')
            return 1

        print('\nLogin success.')
        try:
            count = self._dump_all()
        except (WebAccessError, OSError, ValueError, StopIteration) as err:
            print('Can not dump messages. {}'.format(err))
            return 1
        print('done. Total {} messages.'.format(count))
        return 0


def main() -> None:
    """エントリポイント"""
    sys.exit(MessageDumpApp().run())


if __name__ == '__main__':
    main()
