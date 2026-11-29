# messagedump

T's LOVEのメッセージを一括してダウンロードします

## Description

T's LOVEのメッセージを一括してダウンロードします。
スタイルシートや画像ファイルも合わせてダウンロードするので、実サイトの見栄えをある程度維持したままメッセージを保存することができます。

## Features

- ログインしたユーザのすべてのメッセージを取得します
- スタイルシートと画像ファイルも取得してリンクを調整します
- 取得したメッセージの一覧ページ(index.htmlファイル)を作成します

## Usage

何も指定せずに messagedump コマンドを実行するとログインしたユーザのすべてのメッセージを messages フォルダにダウンロードします。
コマンド実行をするとまず最初に T's LOVE のユーザ名(メールアドレス)とパスワードを聞いてくるので入力してください。
messages フォルダーはコマンドを実行した場所に作成されます。

ダウンロード先はコマンドラインから指定できます。

ダウンロード済みの既存のメッセージファイルを再ダウンロードして上書きするには `--overwrite-html`、スタイルシートを再ダウンロードして上書きするには `--overwrite-stylesheet` を指定します。どちらも既存の画像ファイルは上書きしません。スタイルシートが参照する不足画像を取得する場合は `--overwrite-stylesheet` を指定してください。

```
usage: messagedump [-h] [-o <PATH>] [--overwrite-html] [--overwrite-stylesheet]

options:
  -h, --help             show this help message and exit
  -o, --output <PATH>    destination to dump. (default ./messages)
  --overwrite-html       download and replace existing message HTML
  --overwrite-stylesheet download and replace existing stylesheet
```
- `-o`, `--output`: 保存先（既定値 `./messages`）
- `--overwrite-html`: 既存のメッセージファイルを再取得して更新
- `--overwrite-stylesheet`: 既存のスタイルシートを再取得して更新し、CSSが参照する不足画像を取得

何も指定せずに実行した場合は以下のような画面になります。messagesフォルダにすべてのメッセージがダウンロードされます。

```
> messagedump
messagedump copyright (c) 2026

Enter username and password
user: <ここでユーザ名を入力します>
pass: <ここでパスワードを入力します>

Login success.
Load message_info file.....done.
message id 18983180 (2026-11-23:お誕生日おめでとう (*^▽^)/★*☆♪) processed.
  : (中略)
done. Total <処理したメッセージの総数> messages.
```

## Restriction

- message_id は受信箱・送信箱合わせて重複しないことを想定して実装されています。
