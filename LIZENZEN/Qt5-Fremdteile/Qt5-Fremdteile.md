# Fremdteile in Qt 5.15 (nur 32-Bit-Windows-Paket)

Das 32-Bit-Windows-Paket enthält Qt 5.15.2 über PySide2 5.15.2.1 (LGPL v3). Qt enthält Bausteine anderer Autoren. Die Angaben stammen aus den Dateien qt_attribution.json im Qt-Quellcode (qtbase, qtsvg, qtdeclarative, Version 5.15.2). Weggelassen sind nur Teile, die nicht in den mitgelieferten Qt-Dateien stecken (Android, macOS, WebAssembly, SQLite, Testwerkzeuge, Bausystem, ANGLE, D-Bus, TIFF/WebP). Die Lizenztexte liegen im Ordner Lizenztexte/: je Baustein der Text aus dem Qt-Quellcode (soweit Qt einen eigenen mitliefert) und die allgemeinen Texte nach SPDX-Namen (z. B. MIT.txt, BSD-3-Clause.txt, MPL-2.0.txt).

## Vulkan Memory Allocator
- Lizenz: MIT
- Verwendung in Qt: Memory management for the Vulkan backend of QRhi.
- Copyright: Copyright (c) 2017-2018 Advanced Micro Devices, Inc. All rights reserved.
- Fundstelle: qtbase/src/3rdparty/VulkanMemoryAllocator/qt_attribution.json
- Lizenztext: Lizenztexte/VulkanMemoryAllocator-LICENSE.txt

## Efficient Binary-Decimal and Decimal-Binary Conversion Routines for IEEE Doubles
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core. Configure with -system-doubleconversion or -no-doubleconversion to avoid.
- Copyright: Copyright 2006-2012, the V8 project authors
- Fundstelle: qtbase/src/3rdparty/double-conversion/qt_attribution.json
- Lizenztext: Lizenztexte/doubleconversion-LICENSE.txt

## Easing Equations by Robert Penner
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core (QEasingCurve).
- Copyright: Copyright (c) 2001 Robert Penner
- Fundstelle: qtbase/src/3rdparty/easing/qt_attribution.json
- Lizenztext: Lizenztexte/easing-LICENSE.txt

## forkfd
- Lizenz: MIT
- Verwendung in Qt: Used on most Unix platforms in Qt Core.
- Copyright: Copyright (C) 2016 Intel Corporation / Copyright (C) 2015 Klarälvdalens Datakonsult AB, a KDAB Group company, info@kdab.com
- Fundstelle: qtbase/src/3rdparty/forkfd/qt_attribution.json
- Lizenztext: Lizenztexte/forkfd-LICENSE.txt

## FreeBSD strtoll and strtoull
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core.
- Copyright: Copyright (c) 1992, 1993 The Regents of the University of California. / Copyright (c) 2011 The FreeBSD Foundation
- Fundstelle: qtbase/src/3rdparty/freebsd/qt_attribution.json
- Lizenztext: Lizenztexte/freebsd-LICENSE.txt

## Freetype 2
- Lizenz: FTL OR GPL-2.0
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright 2006-2015 by David Turner, Robert Wilhelm, and Werner Lemberg.
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json
- Lizenztext: Lizenztexte/freetype-LICENSE.txt

## Freetype 2 - zlib
- Lizenz: Zlib
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (C) 1995-2002 Jean-loup Gailly and Mark Adler
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json
- Lizenztext: Lizenztexte/freetype-zlib-ZLIB-LICENSE.txt

## Freetype 2 - Bitmap Distribution Format (BDF) support
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (C) 2001-2002 by Francesco Zappa Nardelli / Copyright 2000 Computing Research Labs, New Mexico State University / Copyright 2001-2002, 2011 Francesco Zappa Nardelli
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json
- Lizenztext: Lizenztexte/freetype-bdf-BDF-LICENSE.txt

## Freetype 2 - Portable Compiled Format (PCF) support
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (C) 2000 by Francesco Zappa Nardelli
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json
- Lizenztext: Lizenztexte/freetype-pcf-PCF-LICENSE.txt

## HarfBuzz-NG
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI. Configure with -system-harfbuzz to force the use of the system library, or -qt-harfbuzz to link statically to the library that is bundled with your Qt version.
- Copyright: Copyright © 2010,2011,2012  Google, Inc. / Copyright © 2012  Mozilla Foundation / Copyright © 2011  Codethink Limited / Copyright © 2008,2010  Nokia Corporation and/or its subsidiary(-ies) / Copyright © 2009  Keith Stribley / Copyright © 2009  Martin Hosken and SIL International / Copyright © 2007  Chris Wilson / Copyright © 2006  Behdad Esfahbod / Copyright © 2005  David Turner / Copyright © 2004,2007,2008,2009,2010  Red Hat, Inc. / Copyright © 1998-2004  David Turner and Werner Lemberg
- Fundstelle: qtbase/src/3rdparty/harfbuzz-ng/qt_attribution.json
- Lizenztext: Lizenztexte/harfbuzz-ng-COPYING.txt

## HarfBuzz
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI. Configure with -system-harfbuzz to force the use of the system library, or -no-harfbuzz to disable the use of HarfBuzz entirely.
- Copyright: Copyright © 2008,2010  Nokia Corporation and/or its subsidiary(-ies) / Copyright © 2006  Behdad Esfahbod / Copyright © 2005  David Turner / Copyright © 2004,2007,2008,2009,2010  Red Hat, Inc. / Copyright © 1998-2004  David Turner and Werner Lemberg
- Fundstelle: qtbase/src/3rdparty/harfbuzz/qt_attribution.json
- Lizenztext: Lizenztexte/harfbuzz-COPYING.txt

## IAccessible2 IDL Specification
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Optionally used in the Windows platform plugin. Configure with -no-accessibility to avoid.
- Copyright: Copyright (c) 2000, 2006 Sun Microsystems, Inc. / Copyright (c) 2006 IBM Corporation / Copyright (c) 2007, 2010, 2012, 2013 Linux Foundation / IAccessible2 is a trademark of the Linux Foundation. The IAccessible2 mark may be used in accordance with the Linux Foundation Trademark Policy to indicate compliance with the IAccessible2 specification.
- Fundstelle: qtbase/src/3rdparty/iaccessible2/qt_attribution.json
- Lizenztext: Lizenztexte/iaccessible2-LICENSE.txt

## sRGB color profile icc file
- Lizenz: ICC License
- Verwendung in Qt: Used in Qt Gui (Embedded into PDF/A-1b files generated by QPrinter/QPdfWriter).
- Copyright: Copyright International Color Consortium, 2015
- Fundstelle: qtbase/src/3rdparty/icc/qt_attribution.json
- Lizenztext: Lizenztexte/icc-sRGB-color-profile-LICENSE.txt

## LibJPEG-turbo
- Lizenz: IJG
- Verwendung in Qt: Used in the qjpeg image plugin. Configure with -system-libjpeg or -no-libjpeg to avoid.
- Copyright: Copyright (C) 2009-2020 D. R. Commander / Copyright (C) 2011-2016 Siarhei Siamashka / Copyright (C) 2015-2016, 2018 Matthieu Darbois / Copyright (C) 2015 Intel Corporation / Copyright (C) 2015 Google, Inc. / Copyright (C) 2013-2014 MIPS Technologies, Inc. / Copyright (C) 2013 Linaro Limited / Copyright (C) 2009-2011 Nokia Corporation and/or its subsidiary(-ies) / Copyright (C) 2009 Pierre Ossman for Cendio AB / Copyright (C) 1999-2006 MIYASAKA Masaru / Copyright (C) 1991-2016 Thomas G. Lane, Guido Vollbeding
- Fundstelle: qtbase/src/3rdparty/libjpeg/qt_attribution.json
- Lizenztext: Lizenztexte/libjpeg-LICENSE.txt

## LibPNG
- Lizenz: Libpng AND libpng-2.0
- Verwendung in Qt: Used in the qpng image plugin. Configure with -system-libpng or -no-libpng to avoid.
- Copyright: Copyright (c) 1998-2018 Glenn Randers-Pehrson / Copyright (c) 2000-2017 Simon-Pierre Cadieux / Copyright (c) 2000-2017 Eric S. Raymond / Copyright (c) 2000-2017 Mans Rullgard / Copyright (c) 2000-2019 Cosmin Truta / Copyright (c) 2000-2017 Gilles Vollant / Copyright (c) 2000-2017 James Yu / Copyright (c) 2000-2017 Mandar Sahastrabuddhe / Copyright (c) 1998-2000 Tom Lane / Copyright (c) 1998-2000 Willem van Schaik / Copyright (c) 1996-1997 Andreas Dilger / Copyright (c) 1996-1997 John Bowler / Copyright (c) 1996-1997 Kevin Bracey / Copyright (c) 1996-1997 Sam Bushell / Copyright (c) 1996-1997 Magnus Holmgren / Copyright (c) 1996-1997 Greg Roelofs / Copyright (c) 1996-1997 Tom Tanner / Copyright (c) 1995-1996 Dave Martindale / Copyright (c) 1995-1996 Paul Schmidt / Copyright (c) 1995-1996 Tim Wegner / Copyright (c) 1995-1996 Guy Eric Schalnat, Group 42, Inc.
- Fundstelle: qtbase/src/3rdparty/libpng/qt_attribution.json
- Lizenztext: Lizenztexte/libpng-LICENSE.txt

## MD4
- Lizenz: Public Domain
- Verwendung in Qt: Used in Qt Core (QCryptographicHash). Configure with -DQT_CRYPTOGRAPHICHASH_ONLY_SHA1 to avoid.
- Copyright: Written by Alexander Peslyak - better known as Solar Designer <solar@openwall.com> - in 2001, and placed in the public domain. There's absolutely no warranty.
- Fundstelle: qtbase/src/3rdparty/md4/qt_attribution.json

## MD4C
- Lizenz: MIT
- Verwendung in Qt: Optionally used in QTextDocument if configured with textmarkdownreader.
- Copyright: Copyright © 2016-2020 Martin Mitáš
- Fundstelle: qtbase/src/3rdparty/md4c/qt_attribution.json
- Lizenztext: Lizenztexte/md4c-LICENSE.md.txt

## MD5
- Lizenz: Public Domain
- Verwendung in Qt: Used in Qt Core (QCryptographicHash). Configure with -DQT_CRYPTOGRAPHICHASH_ONLY_SHA1 to avoid.
- Copyright: Written by Colin Plumb in 1993, no copyright is claimed. / Ian Jackson <ian@chiark.greenend.org.uk>.
- Fundstelle: qtbase/src/3rdparty/md5/qt_attribution.json

## PCRE2
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Optionally used in Qt Core (QRegularExpression). Configure with -system-pcre or -no-pcre to avoid.
- Copyright: Copyright (c) 1997-2020 University of Cambridge / Copyright (c) 2010-2020 Zoltan Herczeg
- Fundstelle: qtbase/src/3rdparty/pcre2/qt_attribution.json
- Lizenztext: Lizenztexte/pcre2-LICENCE.txt

## PCRE2 - Stack-less Just-In-Time Compiler
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Optionally used in Qt Core (QRegularExpression). Configure with -system-pcre or -no-pcre to avoid.
- Copyright: Copyright (c) 2009-2020 Zoltan Herczeg / Copyright 2013-2013 Tilera Corporation(jiwang@tilera.com)
- Fundstelle: qtbase/src/3rdparty/pcre2/qt_attribution.json
- Lizenztext: Lizenztexte/pcre2-sljit-LICENCE-SLJIT.txt

## Pixman
- Lizenz: MIT
- Verwendung in Qt: Used in Qt GUI on ARM NEON.
- Copyright: Copyright © 2009 Nokia Corporation
- Fundstelle: qtbase/src/3rdparty/pixman/qt_attribution.json
- Lizenztext: Lizenztexte/pixman-LICENSE.txt

## Secure Hash Algorithms SHA-384 and SHA-512
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core (QCryptographicHash and QMessageAuthenticationCode)
- Copyright: Copyright (c) 2011 IETF Trust and the persons identified as authors of the code.
- Fundstelle: qtbase/src/3rdparty/rfc6234/qt_attribution.json
- Lizenztext: Lizenztexte/rfc6234-LICENSE.txt

## Secure Hash Algorithm SHA-1
- Lizenz: Public Domain
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Copyright (C) Dominik Reichl <dominik.reichl@t-online.de> / Copyright (C) 2016 The Qt Company Ltd
- Fundstelle: qtbase/src/3rdparty/sha1/qt_attribution.json

## Secure Hash Algorithm SHA-3 - brg_endian
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Copyright (c) 1998-2013, Brian Gladman, Worcester, UK. All rights reserved.
- Fundstelle: qtbase/src/3rdparty/sha3/qt_attribution.json
- Lizenztext: Lizenztexte/sha3_endian-BRG_ENDIAN_LICENSE.txt

## Secure Hash Algorithm SHA-3 - Keccak
- Lizenz: CC0-1.0
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Guido Bertoni, Joan Daemen, Michaël Peeters and Gilles Van Assche. / To the extent possible under law, the implementers have waived all copyright / and related or neighboring rights to the source code in this file.
- Fundstelle: qtbase/src/3rdparty/sha3/qt_attribution.json
- Lizenztext: Lizenztexte/sha3_keccak-CC0_LICENSE.txt

## TinyCBOR
- Lizenz: MIT
- Verwendung in Qt: Used for QCborStreamReader and QCborStreamWriter.
- Copyright: Copyright (C) 2015-2019 Intel Corporation
- Fundstelle: qtbase/src/3rdparty/tinycbor/qt_attribution.json
- Lizenztext: Lizenztexte/tinycbor-LICENSE.txt

## Wintab API
- Lizenz: urn:dje:license:lcs-telegraphics
- Verwendung in Qt: Used in the Qt platform plugin for Windows. Configure with -no-feature-tabletevent to avoid.
- Copyright: Copyright 1991-1998 by LCS/Telegraphics.
- Fundstelle: qtbase/src/3rdparty/wintab/qt_attribution.json
- Lizenztext: Lizenztexte/wintab-LICENSE.txt

## XCB-XInput
- Lizenz: MIT
- Verwendung in Qt: Used in XCB platform plugin if xcb-xinput was not present on the system during Qt configuration or -bundled-xcb-xinput switch was used. To force using xcb-xinput from the system, pass -no-bundled-xcb-xinput.
- Copyright: Copyright (C) 2001-2006 Bart Massey, Jamey Sharp, and Josh Triplett. / Copyright (C) 2006 Peter Hutterer / Copyright (C) 2013 Daniel Martin
- Fundstelle: qtbase/src/3rdparty/xcb/qt_attribution.json
- Lizenztext: Lizenztexte/xcb-xinput-LICENSE.txt

## Data Compression Library (zlib)
- Lizenz: Zlib
- Verwendung in Qt: Optionally used in Qt Core and and development tools. Configure with -system-zlib to avoid.
- Copyright: (C) 1995-2017 Jean-loup Gailly and Mark Adler
- Fundstelle: qtbase/src/3rdparty/zlib/qt_attribution.json
- Lizenztext: Lizenztexte/zlib-LICENSE.txt

## Text Codecs: Big5, Big5-HKSCS
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 2000  Ming-Che Chuang / Copyright (C) 2001, 2002  James Su, Turbolinux Inc. / Copyright (C) 2002  WU Yi, HancomLinux Inc. / Copyright (C) 2001, 2002  Anthony Fok, ThizLinux Laboratory Ltd.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: EUC-JP
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 1999 Serika Kurusugawa.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: EUC-KR
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 1999-2000 Mizi Research Inc.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: ISO 2022-JP (JIS)
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 1999 Serika Kurusugawa.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: Shift-JIS
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 1999 Serika Kurusugawa.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: TSCII
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core.
- Copyright: Copyright (C) 2000 Hans Petter Bieker.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## Text Codec: GBK
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core if ICU is not used. Configure with -icu to avoid.
- Copyright: Copyright (C) 2000 TurboLinux, Inc.  Written by Justin Yu and Sean Chen. / Copyright (C) 2001, 2002 Turbolinux, Inc.  Written by James Su. / Copyright (C) 2001, 2002 ThizLinux Laboratory Ltd.  Written by Anthony Fok.
- Fundstelle: qtbase/src/corelib/codecs/qt_attribution.json

## The Public Suffix List
- Lizenz: MPL-2.0
- Verwendung in Qt: Used in Qt Core to avoid setting "supercookies" in the cookie jar supported by Qt (by the QNetworkCookieJar class).
- Copyright: The list was originally provided by Jo Hermans <jo.hermans@gmail.com>. / It is now maintained on github (https://github.com/publicsuffix/list).
- Fundstelle: qtbase/src/corelib/io/qt_attribution.json

## QEventDispatcher on macOS
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core on macOS.
- Copyright: Copyright (c) 2007-2008, Apple, Inc.
- Fundstelle: qtbase/src/corelib/kernel/qt_attribution.json

## Unicode Character Database (UCD)
- Lizenz: Unicode-DFS-2016
- Verwendung in Qt: Qt Core uses data obtained from UCD files for working with characters and strings.
- Copyright: Copyright (C) 1991-2018 Unicode, Inc.
- Fundstelle: qtbase/src/corelib/text/qt_attribution.json

## Unicode Common Locale Data Repository (CLDR)
- Lizenz: Unicode-DFS-2016
- Verwendung in Qt: Used in Qt Core (QTimeZone, QLocale).
- Copyright: Copyright (C) 1991-2019 Unicode, Inc.
- Fundstelle: qtbase/src/corelib/text/qt_attribution.json

## OpenGL Headers
- Lizenz: MIT
- Verwendung in Qt: Used on Windows and Linux in the OpenGL related headers of Qt GUI.
- Copyright: Copyright (c) 2013-2014 The Khronos Group Inc.
- Fundstelle: qtbase/src/gui/opengl/qt_attribution.json

## OpenGL ES 2 Headers
- Lizenz: MIT
- Verwendung in Qt: Used on Windows and Linux in the OpenGL related headers of Qt GUI.
- Copyright: Copyright (c) 2013-2014 The Khronos Group Inc.
- Fundstelle: qtbase/src/gui/opengl/qt_attribution.json

## Anti-aliasing rasterizer from FreeType 2
- Lizenz: FTL or GPL-2.0
- Verwendung in Qt: Used in Qt GUI.
- Copyright: Copyright 2000-2016 by David Turner, Robert Wilhelm, and Werner Lemberg.
- Fundstelle: qtbase/src/gui/painting/qt_attribution.json
- Lizenztext: Lizenztexte/grayraster-LICENSE.TXT.txt

## Smooth Scaling Algorithm
- Lizenz: BSD-2-Clause AND Imlib2
- Verwendung in Qt: Used in Qt Gui (QImage::transformed() functions).
- Copyright: Copyright (C) 2004, 2005 Daniel M. Duley. / (C) Carsten Haitzler and various contributors. / (C) Willem Monsuwe <willem@stack.nl>
- Fundstelle: qtbase/src/gui/painting/qt_attribution.json

## WebGradients
- Lizenz: MIT
- Verwendung in Qt: Used in Qt GUI to provide presets for QGradient.
- Copyright: Copyright (c) 2017 itmeo
- Fundstelle: qtbase/src/gui/painting/qt_attribution.json

## X Server helper
- Lizenz: X11 AND HPND
- Verwendung in Qt: Used in Qt GUI (QRegion).
- Copyright: Copyright (c) 1987, 1988 X Consortium / Copyright 1987, 1988 by Digital Equipment Corporation, Maynard, Massachusetts.
- Fundstelle: qtbase/src/gui/painting/qt_attribution.json

## Adobe Glyph List For New Fonts
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used by PDF generator to make it easier for reader applications to resolve the original contents of rendered text.
- Copyright: Copyright 2002, 2003, 2005, 2006, 2008, 2010, 2015 Adobe Systems
- Fundstelle: qtbase/src/gui/text/qt_attribution.json

## Vulkan API Registry
- Lizenz: MIT
- Verwendung in Qt: Used to dynamically generate the sources for the QVulkan(Device)Functions classes.
- Copyright: Copyright (c) 2015-2017 The Khronos Group Inc.
- Fundstelle: qtbase/src/gui/vulkan/qt_attribution.json

## JavaScriptCore Macro Assembler
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt QML.
- Copyright: Copyright (C) 2003-2018 Apple Inc. All rights reserved. / Copyright (C) 2007 Justin Haygood (jhaygood@reaktix.com) / Copyright (C) 2007-2009 Torch Mobile, Inc. All rights reserved. (http://www.torchmobile.com/) / Copyright (C) 2009, 2010 University of Szeged / Copyright (C) 2009-2011 STMicroelectronics. All rights reserved. / Copyright (C) 2010 MIPS Technologies, Inc. All rights reserved. / Copyright (C) 2010 Peter Varga (pvarga@inf.u-szeged.hu), University of Szeged / Copyright (C) 2010 MIPS Technologies, Inc. All rights reserved. / Copyright (C) 2010, 2011 Research In Motion Limited. All rights reserved. / Copyright (C) 2011 Google Inc. All rights reserved. / Copyright (C) 2013 Samsung Electronics. All rights reserved. / Copyright (C) 2015 Cisco Systems, Inc. All rights reserved. / Copyright (c) 2002-2009 Vivek Thampi
- Fundstelle: qtdeclarative/src/3rdparty/masm/qt_attribution.json
- Lizenztext: Lizenztexte/masm-LICENSE.txt

## XSVG
- Lizenz: HPND-sell-variant
- Verwendung in Qt: Used in the Qt SVG library.
- Copyright: Copyright 2002 USC/Information Sciences Institute
- Fundstelle: qtsvg/src/svg/qt_attribution.json
