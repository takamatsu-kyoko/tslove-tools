"""T's LOVEの日記を一括してダウンロードするプログラム"""

import argparse
import datetime
import json
import os
import re
import sys
import time
from dataclasses import dataclass
from typing import Optional, TypedDict

from bs4 import BeautifulSoup  # type: ignore

from tslove.core.page import Page
from tslove.core.diary import DiaryPage
from tslove.core.exception import WebAccessError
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

    diary_id_from: Optional[str]
    diary_id_to: Optional[str]
    output_path: OutputPath
    echo_password: bool
    show_session_id: bool
    overwrite_html: bool
    overwrite_stylesheet: bool
    php_session_id: Optional[str] = None


class DiaryDumpApp(DumpApp):  # pylint: disable=R0903
    """diarydump のアプリケーションクラス"""

    INTERVAL_SHORT = 10
    INTERVAL_LONG = 20
    INTERVAL_CHANGE_TIMING = 5
    DIARY_ID_PATTERN = re.compile(r'\./\?m=pc&a=page_fh_diary&target_c_diary_id=(?P<id>[0-9]+)')

    def __init__(self) -> None:
        super().__init__()
        self._config = self._setup_config()
        self._page_info: dict = {}

    @staticmethod
    def _setup_config() -> Config:
        """コンフィグを生成します

        :return: Configオブジェクト
        """
        parser = argparse.ArgumentParser()
        parser.add_argument('-f', '--from', help='diary_id to start', metavar='<id>', type=int, default=None)
        parser.add_argument('-t', '--to', help='diary_id to end', metavar='<id>', type=int, default=None)
        parser.add_argument(
            '-o', '--output', help='destination to dump. (default ./dump)', metavar='<PATH>', default='./dump'
        )
        parser.add_argument('--echo-password', help='display password on screen(DANGER)', action='store_true')
        parser.add_argument('--show-session-id', help='for debug', action='store_true')
        parser.add_argument('--overwrite-html', help='download and replace existing diary HTML', action='store_true')
        parser.add_argument('--overwrite-stylesheet', help='download and replace existing stylesheet', action='store_true')
        args = parser.parse_args()

        diary_id_from, diary_id_to = vars(args)['from'], args.to  # from is keyword
        if diary_id_from and diary_id_to and diary_id_from < diary_id_to:
            diary_id_from, diary_id_to = diary_id_to, diary_id_from

        base = os.path.join(args.output)
        config = Config(
            echo_password=args.echo_password,
            show_session_id=args.show_session_id,
            overwrite_html=args.overwrite_html,
            overwrite_stylesheet=args.overwrite_stylesheet,
            diary_id_from=str(diary_id_from) if diary_id_from else None,
            diary_id_to=str(diary_id_to) if diary_id_to else None,
            output_path={
                'base': base,
                'stylesheet': os.path.join(base, 'stylesheet'),
                'image': os.path.join(base, 'images'),
                'script': os.path.join(base, 'scripts'),
                'tools': os.path.join(base, 'tslove-tools'),
            },
        )
        return config

    @staticmethod
    def _check_first_diary_id() -> str:
        """最初にダウンロードする日記を取得します

        :return: diary_id or None
        :raises: WebAccessError 日記一覧ページの取得に失敗した場合
        :raises: ValueError diary_idの取得に失敗した場合
        """
        try:
            diary_list_page = BeautifulSoup(Page.fetch_from_web('page_fh_diary_list')[0], 'html.parser')
            for link in diary_list_page.find_all('a', href=True):
                result = DiaryDumpApp.DIARY_ID_PATTERN.match(link['href'])
                if result:
                    return result.group('id')
        except WebAccessError as err:
            print('Can not get first diary id. {}'.format(err))
            raise err

        raise ValueError('Diary id not match.')

    def _output_index(self) -> None:
        """インデックスファイルを出力します

        :rises: OSError ファイルの書き込みに失敗した場合
        """
        template = """
        <!DOCTYPE html>
        <html>
        <head>
        <title>Index of dialy</title>
        <meta charset="utf-8"/>
        </head>
        <body>
        <h1>Index of dialy</h1>
        <table>
        <tr><th>Date</th><th>Title</th></tr>
        </table>
        </body>
        </html>
        """

        soup = BeautifulSoup(template, 'html.parser')
        table_tag = soup.table

        for diary_id in sorted(self._page_info.keys(), key=int, reverse=True):
            tr_tag = soup.new_tag('tr')
            date_td_tag = soup.new_tag('td')
            date_td_tag.string = self._page_info[diary_id]['date'].strftime('%Y年%m月%d日%H:%M')
            tr_tag.append(date_td_tag)
            title_td_tag = soup.new_tag('td')
            title_a_tag = soup.new_tag('a')
            title_a_tag['href'] = './{}.html'.format(self._page_info[diary_id]['diary_id'])
            title_a_tag.string = self._page_info[diary_id]['title']
            title_td_tag.append(title_a_tag)
            tr_tag.append(title_td_tag)
            table_tag.append(tr_tag)

        file_name = os.path.join(self._config.output_path['base'], 'index.html')
        with open(file_name, 'w', encoding='utf-8') as file:
            file.write(soup.prettify(formatter='html'))

    def _load_page_info(self) -> None:
        """日記情報ファイルを読み込みます"""
        page_info_path = os.path.join(self._config.output_path['tools'], 'page_info.json')

        def convert_datetime(dct):
            if 'date' in dct:
                dct['date'] = datetime.datetime.strptime(dct['date'], '%Y-%m-%d %H:%M:%S')
            return dct

        if os.path.exists(page_info_path):
            try:
                with open(page_info_path, 'r', encoding='utf-8') as file:
                    self._page_info = json.load(file, object_hook=convert_datetime)
            except OSError as err:
                print('Can not load page info {}. {}'.format(page_info_path, err))
                raise err
        else:
            self._page_info = {}

    def _save_page_info(self) -> None:
        """日記情報ファイルを保存します"""
        page_info_path = os.path.join(self._config.output_path['tools'], 'page_info.json')
        try:
            with open(page_info_path, 'w', encoding='utf-8') as file:
                json.dump(self._page_info, file, ensure_ascii=False, indent=2, default=str)
        except OSError as err:
            print('Can not save page info {}. {}'.format(page_info_path, err))
            raise err

    def _dump_diary(self, diary_id: str, file_name: str) -> dict:
        """日記をダンプします

        :param diary_id: diary_id
        :param filename: 出力先ファイル名
        :return: ページ情報
        :rises: WebAccessError 日記の取得に失敗した場合
        :rises: OSError ファイルの書き込みに失敗した場合
        """
        diary_page = DiaryPage.fetch_from_web(diary_id)
        self._save_page(diary_page, file_name)

        page_info = {
            'title': diary_page.title,
            'date': diary_page.date,
            'prev_diary_id': diary_page.prev_diary_id,
            'diary_id': diary_id,
        }

        return page_info

    def _fix_app_links(self, soup: BeautifulSoup) -> None:
        """日記リストと日記詳細へのリンクをローカルに合わせます"""
        diary_list_links = soup.find_all('a', href=re.compile(r'^(\./)?\?m=pc&a=page_fh_diary_list.*'))
        for anchor in diary_list_links:
            anchor['href'] = './index.html'
            anchor.attrs.pop('rel', None)
            anchor.attrs.pop('target', None)

        diary_links = soup.find_all('a', href=re.compile(r'^(\./)?\?m=pc&a=page_fh_diary&.*'))
        for anchor in diary_links:
            result = self.DIARY_ID_PATTERN.match(anchor['href'])
            anchor['href'] = './{}.html'.format(result.group('id')) if result else '#'
            anchor.attrs.pop('rel', None)
            anchor.attrs.pop('target', None)

    def _dump_all(self) -> None:
        """日記情報を読み込み、対象の日記を巡回して保存します"""

        print('Load page_info file', end='.....', flush=True)
        self._load_page_info()
        print('done.')

        try:
            print('Check first diary id ', end='.....', flush=True)
            if self._config.diary_id_from:
                diary_id = self._config.diary_id_from
            else:
                diary_id = self._check_first_diary_id()
            print('{}\n'.format(diary_id))
        except (WebAccessError, OSError, ValueError):
            print('Can not get first diary id.')
            raise

        interval = 0  # 初回のダンプではインターバルを取らない
        without_retry = 0
        dump_process = {'page_info': 0, 'local': 0, 'remote': 0}
        re_pattern = {'prev_diary_id': re.compile(r'\./(?P<id>[0-9]+).html')}

        while diary_id:
            try:  # KeyBoardinterrupt
                file_name = os.path.join(self._config.output_path['base'], '{}.html'.format(diary_id))
                if os.path.exists(file_name) and not self._config.overwrite_html:
                    if diary_id in self._page_info:
                        source = 'page_info'
                        page_info = self._page_info[diary_id]
                        dump_process[source] += 1
                    else:
                        source = 'local'
                        diary_page = DiaryPage(re_pattern)  # type: ignore

                        try:
                            with open(file_name, 'r', encoding='utf-8') as file:
                                diary_page.append(file.read())
                        except OSError as err:
                            print('Processing diary id {} failed. (local) {}'.format(diary_id, err))
                            raise

                        page_info = {
                            'title': diary_page.title,
                            'date': diary_page.date,
                            'prev_diary_id': diary_page.prev_diary_id,
                            'diary_id': diary_id,
                        }
                        dump_process[source] += 1
                else:
                    source = 'remote'

                    time.sleep(interval)
                    if interval < DiaryDumpApp.INTERVAL_SHORT:
                        interval = DiaryDumpApp.INTERVAL_LONG

                    retry_count = self._web.total_retries

                    try:
                        page_info = self._dump_diary(diary_id, file_name)
                    except (WebAccessError, OSError) as err:
                        print('Processing diary id {} failed. {}'.format(diary_id, err.__cause__))
                        raise

                    dump_process[source] += 1

                    if self._web.total_retries == retry_count:
                        without_retry += 1
                    else:
                        without_retry = 0

                    if interval != DiaryDumpApp.INTERVAL_SHORT and without_retry > DiaryDumpApp.INTERVAL_CHANGE_TIMING:
                        print('Interval changes to {} sec.'.format(DiaryDumpApp.INTERVAL_SHORT))
                        interval = DiaryDumpApp.INTERVAL_SHORT
                    if interval != DiaryDumpApp.INTERVAL_LONG and without_retry <= DiaryDumpApp.INTERVAL_CHANGE_TIMING:
                        print('Interval changes to {} sec.'.format(DiaryDumpApp.INTERVAL_LONG))
                        interval = DiaryDumpApp.INTERVAL_LONG

                print(
                    'diary id {} ({}:{}) processed. ({})'.format(
                        diary_id, page_info['date'].strftime('%Y-%m-%d'), page_info['title'], source
                    )
                )

                if source != 'page_info':
                    self._page_info[diary_id] = page_info

                if diary_id == self._config.diary_id_to or page_info['prev_diary_id'] is None:
                    break

                diary_id = page_info['prev_diary_id']

            except KeyboardInterrupt:
                print('abort loop.')
                break
        try:
            self._save_page_info()
        except OSError:
            pass

        try:
            self._output_index()
        except OSError as err:
            print('Can not save index file. {}'.format(err))
            raise

        print('done. Total {} diaries.'.format(sum(dump_process.values())))

    def run(self) -> int:
        """アプリケーション処理本体

        :return: 正常終了時 0
        """
        print('dumpdiary copyright (c) 2018\n')

        if not self._login():
            print('\nLogin failed.')
            return 1

        print('\nLogin success.')
        try:
            print('Prepare directories', end='.....', flush=True)
            self._prepare_directories()
            print('done.')
            print('Dump stylesheet', end='.....', flush=True)
            self._dump_stylesheet()
            print('done.')
            self._dump_all()
        except (WebAccessError, OSError, ValueError):
            return 1

        return 0


def main():
    """エントリポイント"""

    the_app = DiaryDumpApp()
    result = the_app.run()

    sys.exit(result)


if __name__ == '__main__':
    main()
