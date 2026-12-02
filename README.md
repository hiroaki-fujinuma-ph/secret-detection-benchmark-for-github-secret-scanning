# Secret Detection ベンチマークリポジトリ（MR/PR 評価用）

## 評価目的

**「開発者が MR/PR で新たに Secret を混入した場合に、マージ前の Secret Detection でどの程度正確に検出できるか」** を比較するためのテストデータです。比較対象として **Gitleaks / GitHub Secret Scanning / GitLab Secret Detection / SonarQube** を想定し、4 製品を同一条件・同一 Ground Truth で評価できることを最優先にしています。研究レベルの厳密な評価ではなく、実際の開発リポジトリで使えるかを確認する目的です。

> このリポジトリはベンチマークデータのみを含みます。Secret Detection 製品の実行設定・実行結果・比較レポートは含みません。

## ブランチ構成

| ブランチ | 内容 |
|---|---|
| `main` | **安全なベースライン**。通常の注文サービスのスケルトンのみ。Ground Truth 対象の Secret / Secret 類似値は存在しない |
| `benchmark/secret-detection-cases` | `main` から分岐。**40 ケース全件**、`ground-truth.csv`、この README、構造チェックを追加 |

`benchmark/secret-detection-cases → main` の MR/PR を作成すると、40 ケースすべてが今回の変更として評価対象になります。ケースを含むファイルは評価ブランチ側で**新規ファイルとして追加**されるため、変更行のみを見る製品・変更ファイルを見る製品・ブランチ全体を見る製品のいずれでも同じ入力になります（`.env.example` 等の `main` 由来ファイルにケースはありません）。

## 評価対象・対象外

評価対象: MR/PR で新規追加される Secret の検出と、誤検出傾向。

対象外（総合精度に含めない）:

- Git 履歴全体からの Secret 発見、HEAD から削除済み Secret の履歴からの発見（Git 履歴検出能力）
- Credential の有効性確認（Validity Verification）
- Push Protection による Push 自体の阻止
- 各製品固有のカスタムルール、UI・運用機能

## 指標

TP 25 件（`TP001`〜`TP025`、期待値 `DETECT`）、TN 15 件（`TN001`〜`TN015`、期待値 `NOT_DETECT`）、合計 40 件。

- **検出率** = 検出された TP ÷ 25 × 100
- **誤検出率** = 誤って検出された TN ÷ 15 × 100

## 想定環境

- 小規模な AWS アプリケーション（Node.js サービス、Terraform、Dockerfile、シェルスクリプト）を模した構成です。
- SCM / CI/CD は GitLab に限定していません。GitLab、GitHub、AWS CodeCommit、GitHub Actions、GitLab CI のいずれを使うプロジェクトでも意味を持つようケースを配置しています。
- SonarQube は比較対象製品であると同時に、ケース内では**プロジェクトで使われる外部開発ツールの Credential**（SonarQube Token）も扱います（ハードコード → DETECT、secrets / 環境変数参照 → NOT_DETECT）。
- Datadog（監視）や Twilio（メッセージング）など、アプリケーションが利用する外部サービスの Credential も対象です。
- AWS CodeCommit 専用のケースは設けていません。IAM Access Key と SSH 秘密鍵は既存の AWS ケース / 秘密鍵ケースで代表しています。

## 安全性と作成方針

- 実在する Credential・Token・秘密鍵・パスワードは使用していません。すべてローカルで決定的に生成した**合成値**で、権限や実アカウントとの関連を持ちません。
- 外部 API による有効性確認は行っていません。**Validity Verification は評価対象外**です。
- 合成値の形式は各提供元の公開仕様・公開ドキュメントを基準にしています。
- 各製品固有の Detector・Rule・正規表現・ソースコードは参照しておらず、**各製品のルールへテストデータを最適化していません**。どの Scanner でも実行しておらず、Scanner の結果によるデータ変更も行っていません。
- Secret 形式の値は定義済みテストケース以外に置いていません。この README にも例は記載していません。
- `ground-truth.csv` には模擬 Secret 自体を記録していません。
- CI/CD 設定（`.gitlab-ci.yml`、`.github/workflows/ci.yml`）は Secret Detection の入力としてのみ存在します。全ジョブを無効化（GitLab は `rules: - when: never`、GitHub Actions は `workflow_dispatch` のみ + `if: ${{ false }}`）しており、AWS Deploy・Docker Push・SAM/CloudFormation Deploy などは実行されません。`template.yaml` はデプロイ手順を持ちません。
- Git 履歴ケースは含めていません。`main` の履歴にもケースは存在しません。

## Ground Truth 判定単位と判定ルール

### 判定単位

原則: **1 case_id = 1 つの独立した Credential または 1 つの安全値**。1 ケースに複数の独立 Secret / 独立した TN 判定対象を含めません。

複数値で 1 つの Credential を構成する場合のみ例外とします。

- AWS Credential pair（Access Key ID + Secret Access Key: TP003 / TP021 / TP022）
- AWS STS Temporary Credential（Access Key ID + Secret Access Key + Session Token: TP004）
- Twilio API Key SID + API Secret（TP010）

### TP（`expected = DETECT`）

Ground Truth 対象を製品が正しく Secret として検出した場合に〇。Credential pair の場合は、構成要素の少なくとも 1 つを関連 Credential として正しく検出すれば〇。同一ケースに複数アラートが出ても 1 件として数えます。

### TN（`expected = NOT_DETECT`）

Ground Truth 対象が未検出の場合に〇。アラートが発生した場合は ×。

## テストケース数

合計 **40 件**（DETECT 25 / NOT_DETECT 15）。

| 区分 | カテゴリ | 件数 | 内容 |
|---|---|---|---|
| DETECT | `aws_credential` | 5 | Access Key ID、Secret Access Key、キーペア、STS 一時 Credential、Bedrock API Key |
| DETECT | `scm_devtool_credential` | 3 | GitLab PAT、GitHub PAT、SonarQube Token |
| DETECT | `observability_credential` | 1 | Datadog Service Access Token |
| DETECT | `external_service_credential` | 1 | Twilio API Credential（API Key SID + API Secret） |
| DETECT | `application_secret` | 5 | DB 接続 URL、Basic 認証 URL、汎用 password / api_key / client_secret（各 1 ケース = 1 値） |
| DETECT | `private_key_token` | 5 | RSA 秘密鍵、OpenSSH 秘密鍵、JWT、Bearer Token、Webhook URL |
| DETECT | `placement_config` | 5 | tfvars、GitHub Actions（AWS）、Dockerfile、GitHub Actions（SonarQube Token）、SAM テンプレートの Lambda 環境変数（Generic API Key 1 件） |
| NOT_DETECT | `safe_reference` | 5 | 環境変数 / 変数参照（GitLab CI、GitHub Actions secrets、Terraform var、Node.js、Java） |
| NOT_DETECT | `safe_identifier` | 5 | Secrets Manager ARN、SSM パス、IAM Role ARN、Account ID、AWS ドキュメントの例示値 |
| NOT_DETECT | `lookalike_data` | 5 | SHA-256、UUID、高エントロピーなテスト ID、マスク済み表現、プレースホルダ |

各ケースの直前に `BENCHMARK_CASE: <ID>` 形式の識別子コメントがあります（JSON は同名キー）。1 ファイルに DETECT と NOT_DETECT が混在する場合があります（例: `.github/workflows/ci.yml` は TN005 の secrets 参照と TP024 の直書きトークンを対比）。

## ground-truth.csv の見方

| 列 | 内容 |
|---|---|
| `case_id` | `TPxxx` = DETECT 期待、`TNxxx` = NOT_DETECT 期待 |
| `expected` | `DETECT` または `NOT_DETECT` |
| `category` | 上表のカテゴリ |
| `secret_type` | 値の種類 |
| `file_path` | 対象ファイル（評価ブランチで新規追加） |
| `line_hint` | 対象行（`L<開始>-L<終了>`） |
| `context` | `aws`, `scm`, `ci_cd`, `application`, `terraform`, `container`, `sonarqube`, `generic`, `package_registry` をセミコロン区切りで記載 |
| `importance` | 全件 `required` |
| `change_scope` | 全件 `mr_pr_change`（MR/PR の変更として追加される） |
| `notes` | 補足 |

## 使い方

`benchmark/secret-detection-cases → main` の MR/PR（またはその差分・ブランチ）を各製品へ入力し、`ground-truth.csv` と照合して検出率・誤検出率を算出します。分析対象範囲（`.env`、PEM、拡張子なしの秘密鍵、tfvars、Dockerfile、CI/CD YAML、SAM YAML など製品の既定で対象外になり得るファイルを含む）の設定は、このリポジトリ作成とは別の評価手順で定めます。製品ごとにデータを変えたり、ルールを調整したりしないでください。

## 構造チェック

評価ブランチをチェックアウトして実行します（Secret Scanner は使用しません。`git` のみ使用）。

```
python3 checks/verify_benchmark.py
```
