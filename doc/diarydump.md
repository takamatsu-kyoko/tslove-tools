# diarydump

T's LOVEの日記を一括してダウンロードします

## Description

T's LOVEの日記を一括してダウンロードします。
スタイルシートや画像ファイルも合わせてダウンロードするので、実サイトの見栄えをある程度維持したまま日記を保存することができます。

## Features

- 何も指定しなければログインしたユーザのすべての日記を取得します
- 取得する日記の範囲をdiary_idの値で指定することができます
  - diary_idは日記ページのURLのtarget_c_diary_id= に続く番号です
- スタイルシートと画像ファイルも取得してリンクを調整します
- 取得した日記の一覧ページ(index.htmlファイル)を作成します

## Usage

何も指定せずに diarydump コマンドを実行するとログインしたユーザのすべての日記を dump フォルダにダウンロードします。
コマンド実行をするとまず最初に T's LOVE のユーザ名(メールアドレス)とパスワードを聞いてくるので入力してください。
dump フォルダーはコマンドを実行した場所に作成されます。

ダウンロード先や取得する日記の範囲はコマンドラインから指定できます。

ダウンロード済みの既存の日記ファイルを再ダウンロードして上書きするには `--overwrite-html`、スタイルシートを再ダウンロードして上書きするには `--overwrite-stylesheet` を指定します。どちらも既存の画像ファイルは上書きしません。スタイルシートが参照する不足画像を取得する場合は `--overwrite-stylesheet` を指定してください。

```
usage: diarydump [-h] [-f <id>] [-t <id>] [-o <PATH>] [--overwrite-html] [--overwrite-stylesheet]

options:
  -h, --help             show this help message and exit
  -f, --from <id>        diary_id to start
  -t, --to <id>          diary_id to end
  -o, --output <PATH>    destination to dump. (default ./dump)
  --overwrite-html       download and replace existing diary HTML
  --overwrite-stylesheet download and replace existing stylesheet
```

- `-f`, `--from`: 保存を開始する diary_id
- `-t`, `--to`: 保存を終了する diary_id
- `-o`, `--output`: 保存先（既定値 `./dump`）
- `--overwrite-html`: 既存の日記ファイルを再取得して更新
- `--overwrite-stylesheet`: 既存のスタイルシートを再取得して更新し、CSSが参照する不足画像を取得

何も指定せずに実行した場合は以下のような画面になります。dumpフォルダにすべての日記がダウンロードされます。

```
> diarydump
dumpdiary copyright (c) 2018

Enter username and password
user: <ここでユーザ名を入力します>
pass: <ここでパスワードを入力します>

Login success.
Prepare directories.....done.
Dump stylesheet.....done.
Load page_info file.....done.
Check first diary id .....3073354

diary id 3073354 (2026-10-30:「version 0.4.5 をリリースしました」) processed.
  : (中略)
diary id 1485356 (2014-05-23:お気に入り) processed.
diary id 1481965 (2014-05-18:コミュニティ) processed.
done. Total <処理した日記の総数> diaries.
```

diary_id 2653068 から 2649753 の日記をダウンロードするには以下のように実行します。

```
> diarydump -f 2653068 -t 2649753
dumpdiary copyright (c) 2018

Enter username and password
user: <ここでユーザ名を入力します>
pass: <ここでパスワードを入力します>

Login success.
Prepare directories.....done.
Dump stylesheet.....done.
Load page_info file.....done.
Check first diary id .....2653068

diary id 2653068 (2020-04-16:普段着) processed.
diary id 2651906 (2020-04-13:化粧品の代謝) processed.
diary id 2649753 (2020-04-08:メイクをしない高松 響子 がいる) processed.
done. Total 3 diaries.
```

## Restriction

- 日記と同時に取得できるコメントは100件までです。100件以上のコメントがついている場合は先頭の100件が取得されます。

## Notes

- 自分の日記以外の diary_id を指定して取得することも可能ですが、相手の方に足跡を連続してつけることになるのでご注意ください。
