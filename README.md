# ASTOLAT-29

A tool to convert `.html` files downloaded from Archive of Our Own (AO3) into `.epub` files with generated covers.

This project is named after our goddess astolat and the day AO3 went down for a long, long maintenance break (October 29, 2026).

## What it does

Batch-converts AO3 HTML downloads into EPUB 2 books with generated covers.

- The same commands work for one book or many.
- The cover template was made by me.
- Supports English and Chinese works, single-chapter and multi-chapter books, summaries, notes, multiple authors, and embedded images. Summaries, notes, and images are optional.
- Remote images require internet access.

## How to use

Python 3.10 or later and Make are required. Keep the supplied template in `3-template/`, fonts in `resources/fonts/`, and stylesheets in `resources/css/`.

Conversion follows `0-raw/` → `1-build/` → `2-dist/` and leaves source files unchanged. Run commands from the project root:

1. Run `make setup` once to install dependencies.
2. Place AO3 `.html` or `.htm` files and any local image assets in `0-raw/`.
3. Run `make dist`. Each finished EPUB is saved in `2-dist/` as `title [word count][authors][YYYYMMDD].epub`. The word count includes commas, the date is the publication date, and multiple author names are joined with `, `.

To edit before packaging, run `make unpack`, edit the files in `1-build/`, and then run `make pack`.

Generated filenames, including `.epub`, are limited to 180 UTF-8 bytes. Long titles are shortened first; author names are shortened only if necessary. Book metadata and content remain unchanged.

`make dist` runs `make unpack` followed by `make pack`. `make cover` regenerates covers. `make reset` clears `0-raw/` and `1-build/` while preserving `.gitkeep` files and all files in `2-dist/`.

### Other commands

| Command | Action |
| --- | --- |
| `make cover` | Regenerate covers for all source HTML files. |
| `make reset` | Delete the contents of `0-raw/` and `1-build/`, preserving `.gitkeep` files and all files in `2-dist/`. |
| `make help` | List available commands. |

`make unpack` asks `Overwrite? [Y/N]` for each existing build. `Y` rebuilds it, while `N` or unavailable input keeps it. Failed conversions preserve the old build. `make pack` and `make dist` ask before replacing a same-named EPUB. Choose `Y` to replace it or `N` to keep it and save a numbered copy (for example, ` 1.epub`). Generated names remain within 180 UTF-8 bytes. If unpacking returns an error, `make dist` stops before packaging.

Books are processed independently, so a failure does not stop the remaining books. Any failure returns a nonzero exit status. Sources with conflicting output paths are reported as failures. To start fresh, run `make reset` before adding new sources.

Each batch command prints a completion message in the terminal with succeeded and skipped counts, plus a failure count if any books fail.

## Language differences

AO3's **Language** field determines the cover title font and body paragraph indentation.

| Language | Cover title font | First-line indent |
| --- | --- | --- |
| English | Gelasio | `1.5em` |
| Chinese | Noto Serif SC | `2em` |

All covers use Gelasio for author names and Rubik for the information block. Gelasio and Rubik were chosen to resemble the Georgia and Lucida Grande fonts used on AO3's website, respectively.

![English example cover](resources/images/cover-example-en.jpg)

---

# ASTOLAT-29（中文）

用于将从Archive of Our Own（AO3）下载的`.html`文件转换为带有自动生成封面的`.epub`文件。

项目以我们的女神astolat，以及AO3因一次漫长、漫长的维护而停机的日子（2026年10月29日）命名。

## 功能

将AO3下载的HTML批量转换为EPUB 2电子书，并自动生成封面。

- 单本或多本书均使用相同命令。
- 封面模板由我制作。
- 支持英文和中文作品、单章及多章电子书、简介、注释、多位作者及嵌入图片。简介、注释和图片均可缺省。
- 远程图片需要联网获取。

## 使用方法

需要Python 3.10或更高版本及Make。保留`3-template/`中的封面模板、`resources/fonts/`中的字体和`resources/css/`中的样式表。

转换流程为`0-raw/` → `1-build/` → `2-dist/`，不会修改源文件。请在项目根目录执行：

1. 首次使用时，运行`make setup`安装依赖。
2. 将AO3下载的`.html`或`.htm`文件及所需的本地图片资源放入`0-raw/`。
3. 运行`make dist`，生成的EPUB将保存到`2-dist/`，命名为`标题 [字数][作者][YYYYMMDD].epub`。字数带千位分隔逗号，日期为发布日期，多位作者的名字以`, `（逗号加空格）连接。

生成的文件名（含`.epub`）最多占180个UTF-8字节。超长时优先截短标题，必要时再截短作者名；书内元数据和正文保持原样。

如需在打包前编辑：运行`make unpack`，修改`1-build/`中的文件，再运行`make pack`。

`make dist`依次执行`make unpack`和`make pack`。`make cover`重新生成封面。`make reset`清空`0-raw/`和`1-build/`，保留`.gitkeep`文件及`2-dist/`中的全部文件。


### 其他命令

| 命令 | 功能 |
| --- | --- |
| `make cover` | 为所有源HTML文件重新生成封面。 |
| `make reset` | 删除`0-raw/`和`1-build/`中的内容，保留`.gitkeep`文件及`2-dist/`中的全部文件。 |
| `make help` | 列出可用命令。 |

`make unpack`遇到已有构建时逐本询问`Overwrite? [Y/N]`。输入`Y`重新生成，输入`N`或无法读取输入时保留旧构建。转换失败时也保留旧构建。`make pack`和`make dist`遇到同名EPUB时会询问是否覆盖。输入`Y`替换，输入`N`保留原文件并另存为带序号的副本，例如` 1.epub`。生成的文件名仍不超过180个UTF-8字节。如果解包阶段报错，`make dist`将在打包前停止。

每本书独立处理，单本失败不会中断其余作品的处理。如有失败，命令返回非零退出状态。输出路径冲突的源文件会被报告为失败。如需重新开始，请先运行`make reset`，再放入新的源文件。

每个批处理命令结束后，都会在终端显示完成提示及成功、跳过数量；如有失败，也会显示失败数量。

## 语言差异

根据AO3的**Language**字段选择封面标题字体和正文段落缩进。

| 语言 | 封面标题字体 | 首行缩进 |
| --- | --- | --- |
| 英文 | Gelasio | `1.5em` |
| 中文 | Noto Serif SC | `2em` |

所有封面的作者名使用Gelasio，信息栏使用Rubik。选择Gelasio和Rubik，是为了分别模仿AO3网页上的Georgia和Lucida Grande字体。

![中文示例封面](resources/images/cover-example-cn.jpg)
