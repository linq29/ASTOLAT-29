# ASTOLAT-29 (English)

Convert HTML downloads from Archive of Our Own (AO3) into EPUB 2 books with generated covers.

This project is named after our goddess astolat and the day AO3 went down for a long, long maintenance break (October 29, 2026).

## Usage

Python 3.10 or later, Make, and the cover template and fonts in `3-template/` are required. Run commands from the project root.

1. Run `make setup` once to install dependencies.
2. Place exactly one AO3 `.html` or `.htm` file and any local image assets in `0-raw/`.
3. Run `make dist`. The finished EPUB is saved in `2-dist/`.

To edit the book before packaging, run `make unpack`, edit the files in `1-build/`, and then run `make pack`.

| Command | Action |
| --- | --- |
| `make cover` | Regenerate the cover from the source HTML metadata. |
| `make reset` | Delete the contents of `0-raw/` and `1-build/`, preserving `.gitkeep` files and all files in `2-dist/`. |
| `make help` | List available commands. |

Existing builds and EPUBs are never overwritten. Before converting another book, run `make reset` and then add its source files.

## Supported content

- English and Chinese works, with language-specific paragraph indentation and cover title fonts selected from AO3's Language field.
  - English works use Georgia for cover titles and a `1.5em` first-line indent for body paragraphs.
- Single-chapter and multi-chapter books, including summaries, notes, and afterwords. (Conversion also works when these sections are absent.)
- Multiple authors and embedded images. Remote images require network access.

---

# ASTOLAT-29（中文）

本项目可以把从Archive of Our Own（AO3）下载的HTML文件转换为EPUB 2电子书，并自动生成封面。

项目以我们的女神astolat和AO3的停机维护日（2026年10月29日）命名。

## 使用方法

需要Python 3.10或更高版本、Make，以及`3-template/`中的封面模板和字体。请在项目根目录执行命令。

1. 首次使用时，运行`make setup`安装依赖。
2. 将一个AO3下载的`.html`或`.htm`文件及所需的本地图片资源放入`0-raw/`，确保其中只有一个HTML文件。
3. 运行`make dist`，生成的EPUB将保存到`2-dist/`。

如需在打包前编辑电子书，先运行`make unpack`，修改`1-build/`中的文件，再运行`make pack`。

| 命令 | 功能 |
| --- | --- |
| `make cover` | 根据源HTML中的元数据重新生成封面。 |
| `make reset` | 删除`0-raw/`和`1-build/`中的内容，保留`.gitkeep`文件及`2-dist/`中的全部文件。 |
| `make help` | 列出可用命令。 |

已有的构建目录和EPUB不会被覆盖。转换下一本书前，先运行`make reset`，再放入新的源文件。

## 支持内容

- 英文和中文作品，根据AO3的Language字段选择相应的段落缩进和封面标题字体。
  - 中文作品的封面标题使用思源宋体，正文段落首行缩进`2em`（两个汉字宽度）。
- 单章及多章作品，包括简介、注释和后记。（作品没有上述内容时，也能正常转换。）
- 多位作者及嵌入图片。远程图片需要联网获取。
