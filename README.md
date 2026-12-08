# ASTOLAT-29 (English)

Batch-convert HTML downloads from Archive of Our Own (AO3) into EPUB 2 books with generated covers. One book or many use the same commands.

This project is named after our goddess astolat and the day AO3 went down for a long, long maintenance break (October 29, 2026).

## Usage

Python 3.10 or later, Make, and the cover template and fonts in `3-template/` are required. Run commands from the project root.

1. Run `make setup` once to install dependencies.
2. Place AO3 `.html` or `.htm` files and any local image assets in `0-raw/`.
3. Run `make dist`. Each finished EPUB is saved in `2-dist/` as `title [word count][authors][YYYYMMDD].epub`. The word count includes commas, `YYYYMMDD` is the publication date, and multiple author names are joined with `, `.

To edit the book before packaging, run `make unpack`, edit the files in `1-build/`, and then run `make pack`.

| Command | Action |
| --- | --- |
| `make cover` | Regenerate covers for all source HTML files. |
| `make reset` | Delete the contents of `0-raw/` and `1-build/`, preserving `.gitkeep` files and all files in `2-dist/`. |
| `make help` | List available commands. |

`make pack` and `make dist` overwrite existing EPUBs with the same filename. Replacement happens only after the new archive is complete; packaging failures leave the previous EPUB intact. `make unpack` skips existing builds, and `make dist` reuses them, preserving manual edits.

Books are processed independently, so a failure does not stop the remaining books. Any failure returns a nonzero exit status. Sources with conflicting output paths are reported as failures. To start fresh, run `make reset` before adding new sources.

Each batch command prints a completion message in the terminal with succeeded and skipped counts, plus a failure count if any books fail.

To select one book, pass its path to a script, for example: `.venv/bin/python py/dist.py 0-raw/work.html`.

## Supported content

- English and Chinese works, with language-specific paragraph indentation and cover title fonts selected from AO3's Language field.
  - English works use Georgia for cover titles and a `1.5em` first-line indent for body paragraphs.
- Single-chapter and multi-chapter books, including summaries, notes, and afterwords. (Conversion also works when these sections are absent.)
- Multiple authors and embedded images. Remote images require network access.

---

# ASTOLAT-29（中文）

本项目可将从Archive of Our Own（AO3）下载的HTML文件批量转换为EPUB 2电子书，并自动生成封面。一本或多本书均使用相同命令。

项目以我们的女神astolat和AO3的停机维护日（2026年10月29日）命名。

## 使用方法

需要Python 3.10或更高版本、Make，以及`3-template/`中的封面模板和字体。请在项目根目录执行命令。

1. 首次使用时，运行`make setup`安装依赖。
2. 将AO3下载的`.html`或`.htm`文件及所需的本地图片资源放入`0-raw/`。
3. 运行`make dist`，生成的EPUB将保存到`2-dist/`，命名为`标题 [字数][作者][YYYYMMDD].epub`。字数带千位分隔逗号，`YYYYMMDD`为发布日期，多位作者的名字以`, `（逗号加空格）连接。

如需在打包前编辑电子书，先运行`make unpack`，修改`1-build/`中的文件，再运行`make pack`。

| 命令 | 功能 |
| --- | --- |
| `make cover` | 为所有源HTML文件重新生成封面。 |
| `make reset` | 删除`0-raw/`和`1-build/`中的内容，保留`.gitkeep`文件及`2-dist/`中的全部文件。 |
| `make help` | 列出可用命令。 |

`make pack`和`make dist`会覆盖已有的同名EPUB。新文件完整生成后才会替换旧文件；打包失败时，原有EPUB保持完整。`make unpack`跳过已有构建目录，`make dist`则复用它们，保留手动修改。

每本书独立处理，单本失败不会中断其余作品的处理。如有失败，命令返回非零退出状态。输出路径冲突的源文件会被报告为失败。如需重新开始，请先运行`make reset`，再放入新的源文件。

每个批处理命令结束后，都会在终端显示完成提示及成功、跳过数量；如有失败，也会显示失败数量。

如需只转换一本书，可向脚本传入文件路径，例如：`.venv/bin/python py/dist.py 0-raw/work.html`。

## 支持内容

- 英文和中文作品，根据AO3的Language字段选择相应的段落缩进和封面标题字体。
  - 中文作品的封面标题使用思源宋体，正文段落首行缩进`2em`（两个汉字宽度）。
- 单章及多章作品，包括简介、注释和后记。（作品没有上述内容时也能正常转换。）
- 多位作者及嵌入图片。远程图片需要联网获取。
