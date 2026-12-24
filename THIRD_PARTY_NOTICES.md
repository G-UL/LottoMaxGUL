# Third-party notices

LottoMaxGUL's own code is under the MIT License (see `LICENSE`). It uses the third-party
software and data below, each under its own license. None of it is committed to this
repository: npm and pip install it, and each package keeps its own license file.

## Data

**Canada Lottery Draw History** by [Lottizen](https://lottizen.com), on
[Kaggle](https://www.kaggle.com/datasets/lottizen/canada-lottery-draw-history),
licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
Winning numbers originally published by OLG, BCLC, WCLC, Loto-Québec and Atlantic Lottery.
We import the Lotto Max draws and do not change them (see `docs/DATA.md`).

## Frontend libraries (served to the browser)

Installed by npm from `package.json`; the versions are the ones installed at the time of
writing.

| Package | Version | License | Copyright |
|---|---|---|---|
| [angular](https://github.com/angular/angular.js) | 1.8.3 | MIT | Copyright (c) 2016 Angular |
| [angular-route](https://github.com/angular/angular.js) | 1.8.3 | MIT | Copyright (c) 2016 Angular |
| [chart.js](https://github.com/chartjs/Chart.js) | 2.9.4 | MIT | Copyright (c) 2018 Chart.js Contributors |
| [angular-chart.js](https://github.com/jtblin/angular-chart.js) | 1.1.1 | BSD-2-Clause | Copyright (c) Jerome Touffe-Blin ("Author") |

Installed as dependencies of chart.js:

| Package | Version | License | Copyright |
|---|---|---|---|
| chartjs-color | 2.4.1 | MIT | Copyright (c) 2012 Heather Arthur |
| chartjs-color-string | 0.6.0 | MIT | Copyright (c) 2011 Heather Arthur |
| color-convert | 1.9.3 | MIT | Copyright (c) 2011-2016 Heather Arthur |
| color-name | 1.1.4 | MIT | Copyright (c) 2015 Dmitry Ivanov |
| moment | 2.31.0 | MIT | Copyright (c) OpenJS Foundation and other contributors |

### MIT License (all MIT packages above, with their own copyright line)

```
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### BSD 2-Clause License (angular-chart.js)

```
Copyright (c) Jerome Touffe-Blin ("Author")
All rights reserved.

The BSD License

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions
are met:

1. Redistributions of source code must retain the above copyright
   notice, this list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright
   notice, this list of conditions and the following disclaimer in the
   documentation and/or other materials provided with the distribution.

THIS SOFTWARE IS PROVIDED BY THE AUTHOR AND CONTRIBUTORS ``AS IS'' AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR
PURPOSE ARE DISCLAIMED.  IN NO EVENT SHALL THE AUTHOR OR CONTRIBUTORS
BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR
BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY,
WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE
OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN
IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## Python packages (server side, not distributed)

Installed by pip from `requirements.txt`; see each package for its full license.

| Package | Version | License |
|---|---|---|
| Django | 5.2.20 | BSD-3-Clause |
| djangorestframework | 3.18.3 | BSD-3-Clause |
| kagglehub | 1.0.4 | Apache-2.0 |
| kagglesdk (dependency of kagglehub) | 0.1.40 | Apache-2.0 |
| python-dotenv | 1.2.4 | BSD-3-Clause |
| requests | 2.34.2 | Apache-2.0 |

## Trademarks

Lotto Max is a trademark of its lottery operators. This is an unofficial project, not
affiliated with or endorsed by OLG, BCLC or any lottery operator, and it uses none of
their logos or images.
