# Fremdteile in Qt

Qt (über PySide6 mitgeliefert, LGPL v3) enthält Bausteine anderer Autoren. Die Angaben stammen aus den Dateien qt_attribution.json im Qt-Quellcode (qtbase, qtsvg, qtimageformats, qtwayland; Qt 6.9.3, ergänzt um Qt 6.12.1). Weggelassen sind nur Teile, die nicht in den mitgelieferten Qt-Modulen stecken (Testwerkzeuge, Bausystem, Android, iOS, WebAssembly, SQLite, Public Suffix List). Manche Einträge betreffen nur ein Betriebssystem (z. B. Wayland nur Linux, Cocoa nur macOS). Die Lizenztexte liegen im Ordner Lizenztexte/.

Zusätzlich im Linux-Paket: ICU 73 (International Components for Unicode), Unicode-Lizenz, Text in Lizenztexte/ICU-LICENSE.txt.

## Vulkan Memory Allocator
- Lizenz: MIT
- Verwendung in Qt: Memory management for the Vulkan backend of QRhi.
- Copyright: Copyright (c) 2017-2024 Advanced Micro Devices, Inc. All rights reserved.
- Fundstelle: qtbase/src/3rdparty/VulkanMemoryAllocator/qt_attribution.json

## BLAKE2 (reference implementation)
- Lizenz: CC0-1.0 OR Apache-2.0
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Copyright 2012, Samuel Neves <sneves@dei.uc.pt>
- Fundstelle: qtbase/src/3rdparty/blake2/qt_attribution.json

## Efficient Binary-Decimal and Decimal-Binary Conversion Routines for IEEE Doubles
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core. Configure with -system-doubleconversion or -no-doubleconversion to avoid.
- Copyright: Copyright 2006-2012, the V8 project authors
- Fundstelle: qtbase/src/3rdparty/double-conversion/qt_attribution.json

## Easing Equations by Robert Penner
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core (QEasingCurve).
- Copyright: Copyright (c) 2001 Robert Penner
- Fundstelle: qtbase/src/3rdparty/easing/qt_attribution.json

## Emoji Segmenter
- Lizenz: Apache-2.0
- Verwendung in Qt: Used in QtGui for parsing complex emoji sequences. Can be configured using the -emojisegmenter option.
- Copyright: Copyright 2019 Google LLC
- Fundstelle: qtbase/src/3rdparty/emoji-segmenter/qt_attribution.json

## forkfd
- Lizenz: MIT
- Verwendung in Qt: Used on most Unix platforms in Qt Core.
- Copyright: Copyright (C) 2016 Intel Corporation Copyright (C) 2015 Klarälvdalens Datakonsult AB, a KDAB Group company, info@kdab.com
- Fundstelle: qtbase/src/3rdparty/forkfd/qt_attribution.json

## Freetype 2
- Lizenz: FTL OR GPL-2.0-only
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (c) 2007-2014 Adobe Systems Incorporated / Copyright (c) 2004-2025 Albert Chin-A-Young / Copyright (c) 2018-2025 Armin Hasitzka, David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2000 Computing Research Labs, New Mexico State University / Copyright (c) 1996-2025 David Turner, Robert Wilhelm, Dominik Röttsches, and Werner Lemberg / Copyright (c) 2004-2025 David Turner, Robert Wilhelm, Werner Lemberg and George Williams / Copyright (c) 2022-2025 David Turner, Robert Wilhelm, Werner Lemberg, and Moazin Khatti / Copyright (c) 2008-2025 David Turner, Robert Wilhelm, Werner Lemberg, and suzuki toshiya / Copyright (c) 2003-2025 David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2005-2025 David Turner / Copyright (c) 2007-2025 Derek Clegg and Michael Toftdal / Copyright (c) 2007 Dmitry Timoshkov for Codeweavers / Copyright (c) 2001-2015 Francesco Zappa Nardelli / Copyright (c) 2005, 2007, 2008, 2013 George Williams / Copyright (c) 2013-2025 Google, Inc. Google Author(s) Behdad Esfahbod and Stuart Gill / Copyright (c) 2013-2022 Google, Inc. / Copyright (c) 2003 Huw D M Davies for Codeweavers / Copyright (c) 2010-2025 Joel Klinghed / Copyright (c) 1996-2025 Just van Rossum, David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2003-2025 Masatake YAMATO and Redhat K.K. / Copyright (c) 2004-2025 Masatake YAMATO, Redhat K.K, David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2019-2025 Nikhil Ramakrishnan, David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2009-2025 Oran Agra and Mickey Gabel / Copyright (c) 2007-2025 Rahul Bhalerao <rahul.bhalerao@redhat.com> / Copyright (c) 2002-2025 Roberto Alameda / Copyright (c) 2015-2025 Werner Lemberg / Copyright (c) 2004-2025 suzuki toshiya, Masatake YAMATO, Red Hat K.K., David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2019 nyorain / Copyright (c) 2022-2025 David Turner, Robert Wilhelm, Werner Lemberg, George Williams, and Dominik Röttsches / Copyright (C) 2009, 2023 Red Hat, Inc.
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json

## Freetype 2 - zlib
- Lizenz: Zlib
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (C) 1995-2024 Jean-loup Gailly and Mark Adler
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json

## Freetype 2 - Bitmap Distribution Format (BDF) support
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (c) 2000 Computing Research Labs, New Mexico State University / Copyright (c) 2001-2014 Francesco Zappa Nardelli
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json

## Freetype 2 - Portable Compiled Format (PCF) support
- Lizenz: MIT AND MIT-open-group
- Verwendung in Qt: Optionally used in Qt GUI and platform plugins. Configure with -no-freetype, or -system-freetype to avoid.
- Copyright: Copyright (c) 2001, 2012 David Turner, Robert Wilhelm, and Werner Lemberg / Copyright (c) 2000-2014 Francesco Zappa Nardelli / Copyright (c) 1990, 1994, 1998 The Open Group
- Fundstelle: qtbase/src/3rdparty/freetype/qt_attribution.json

## HarfBuzz-NG
- Lizenz: MIT
- Verwendung in Qt: Optionally used in Qt GUI. Configure with -system-harfbuzz to force the use of the system library, or -qt-harfbuzz to link statically to the library that is bundled with your Qt version.
- Copyright: Copyright © 2010-2022 Google, Inc. / Copyright © 2015-2020 Ebrahim Byagowi / Copyright © 2019,2020 Facebook, Inc. / Copyright © 2012,2015 Mozilla Foundation / Copyright © 2011 Codethink Limited / Copyright © 2008,2010 Nokia Corporation and/or its subsidiary(-ies) / Copyright © 2009 Keith Stribley / Copyright © 2011 Martin Hosken and SIL International / Copyright © 2007 Chris Wilson / Copyright © 2005,2006,2020,2021,2022,2023 Behdad Esfahbod / Copyright © 2004,2007,2008,2009,2010,2013,2021,2022,2023 Red Hat, Inc. / Copyright © 1998-2005 David Turner and Werner Lemberg / Copyright © 2016 Igalia S.L. / Copyright © 2022 Matthias Clasen / Copyright © 2018,2021 Khaled Hosny / Copyright © 2018,2019,2020 Adobe, Inc / Copyright © 2013-2015 Alexei Podtelezhnikov
- Fundstelle: qtbase/src/3rdparty/harfbuzz-ng/qt_attribution.json

## sRGB color profile icc file
- Lizenz: LicenseRef-ICC-License
- Verwendung in Qt: Used in Qt Gui (Embedded into PDF/A-1b files generated by QPrinter/QPdfWriter).
- Copyright: Copyright International Color Consortium, 2015
- Fundstelle: qtbase/src/3rdparty/icc/qt_attribution.json

## LibJPEG-turbo
- Lizenz: IJG AND BSD-3-Clause
- Verwendung in Qt: Used in the qjpeg image plugin. Configure with -system-libjpeg or -no-libjpeg to avoid.
- Copyright: 
- Fundstelle: qtbase/src/3rdparty/libjpeg/qt_attribution.json

## LibPNG
- Lizenz: Libpng AND libpng-2.0
- Verwendung in Qt: Used in the qpng image plugin. Configure with -system-libpng or -no-libpng to avoid.
- Copyright: Copyright (c) 1995-2025 The PNG Reference Library Authors / Copyright (c) 2000-2025 Cosmin Truta / Copyright (c) 1998-2018 Glenn Randers-Pehrson / Copyright (c) 1996-1997 Andreas Dilger / Copyright (c) 1995-1996 Guy Eric Schalnat, Group 42, Inc. / Copyright (c) 2000-2017 Simon-Pierre Cadieux / Copyright (c) 2000-2017 Eric S. Raymond / Copyright (c) 2000-2017 Mans Rullgard / Copyright (c) 2000-2017 Gilles Vollant / Copyright (c) 2000-2017 James Yu / Copyright (c) 2000-2017 Mandar Sahastrabuddhe / Copyright (c) 1998-2000 Tom Lane / Copyright (c) 1998-2000 Willem van Schaik / Copyright (c) 1996-1997 John Bowler / Copyright (c) 1996-1997 Kevin Bracey / Copyright (c) 1996-1997 Sam Bushell / Copyright (c) 1996-1997 Magnus Holmgren / Copyright (c) 1996-1997 Greg Roelofs / Copyright (c) 1996-1997 Tom Tanner / Copyright (c) 1995-1996 Dave Martindale / Copyright (c) 1995-1996 Paul Schmidt / Copyright (c) 1995-1996 Tim Wegner
- Fundstelle: qtbase/src/3rdparty/libpng/qt_attribution.json

## MD4
- Lizenz: CC0-1.0
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Written by Alexander Peslyak - better known as Solar Designer <solar@openwall.com> - in 2001, and placed in the public domain. There's absolutely no warranty.
- Fundstelle: qtbase/src/3rdparty/md4/qt_attribution.json

## MD4C
- Lizenz: MIT
- Verwendung in Qt: Optionally used in QTextDocument if configured with textmarkdownreader.
- Copyright: Copyright © 2016-2024 Martin Mitáš
- Fundstelle: qtbase/src/3rdparty/md4c/qt_attribution.json

## MD5
- Lizenz: CC0-1.0
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Written by Colin Plumb in 1993, no copyright is claimed. Ian Jackson <ian@chiark.greenend.org.uk>.
- Fundstelle: qtbase/src/3rdparty/md5/qt_attribution.json

## PCRE2
- Lizenz: LicenseRef-BSD-3-Clause-with-PCRE2-Binary-Like-Packages-Exception
- Verwendung in Qt: Optionally used in Qt Core (QRegularExpression). Configure with -system-pcre or -no-pcre to avoid.
- Copyright: Copyright (c) 1997-2024 University of Cambridge / Copyright (c) 2010-2024 Zoltan Herczeg
- Fundstelle: qtbase/src/3rdparty/pcre2/qt_attribution.json

## PCRE2 - Stack-less Just-In-Time Compiler
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Optionally used in Qt Core (QRegularExpression). Configure with -system-pcre or -no-pcre to avoid.
- Copyright: Copyright (c) 2009-2024 Zoltan Herczeg
- Fundstelle: qtbase/src/3rdparty/pcre2/qt_attribution.json

## Pixman
- Lizenz: MIT
- Verwendung in Qt: Used in Qt GUI on ARM NEON.
- Copyright: Copyright © 2009 Nokia Corporation
- Fundstelle: qtbase/src/3rdparty/pixman/qt_attribution.json

## Secure Hash Algorithms SHA-384 and SHA-512
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core (QCryptographicHash and QMessageAuthenticationCode)
- Copyright: Copyright (c) 2011 IETF Trust and the persons identified as authors of the code.
- Fundstelle: qtbase/src/3rdparty/rfc6234/qt_attribution.json

## Secure Hash Algorithm SHA-1
- Lizenz: LicenseRef-SHA1-Public-Domain
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Copyright (C) Dominik Reichl <dominik.reichl@t-online.de> / Copyright (C) 2016 The Qt Company Ltd
- Fundstelle: qtbase/src/3rdparty/sha1/qt_attribution.json

## Secure Hash Algorithm SHA-3 - brg_endian
- Lizenz: BSD-2-Clause
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Copyright (c) 1998-2013, Brian Gladman, Worcester, UK. All rights reserved.
- Fundstelle: qtbase/src/3rdparty/sha3/qt_attribution.json

## Secure Hash Algorithm SHA-3 - Keccak
- Lizenz: CC0-1.0
- Verwendung in Qt: Used in Qt Core (QCryptographicHash).
- Copyright: Guido Bertoni, Joan Daemen, Michaël Peeters and Gilles Van Assche. To the extent possible under law, the implementers have waived all copyright and related or neighboring rights to the source code in this file.
- Fundstelle: qtbase/src/3rdparty/sha3/qt_attribution.json

## SipHash Algorithm
- Lizenz: CC0-1.0
- Verwendung in Qt: Used in Qt Core (QHash)
- Copyright: Copyright (C) 2012-2014 Jean-Philippe Aumasson / Copyright (C) 2012-2014 Daniel J. Bernstein <djb@cr.yp.to> / Copyright (C) 2016 Intel Corporation
- Fundstelle: qtbase/src/3rdparty/siphash/qt_attribution.json

## TinyCBOR
- Lizenz: MIT
- Verwendung in Qt: Used for QCborStreamReader and QCborStreamWriter.
- Copyright: Copyright (C) 2015-2021 Intel Corporation
- Fundstelle: qtbase/src/3rdparty/tinycbor/qt_attribution.json

## Wintab API
- Lizenz: LicenseRef-Lcs-Telegraphics
- Verwendung in Qt: Used in the Qt platform plugin for Windows. Configure with -no-feature-tabletevent to avoid.
- Copyright: Copyright 1991-1998 by LCS/Telegraphics.
- Fundstelle: qtbase/src/3rdparty/wintab/qt_attribution.json

## XCB-XInput
- Lizenz: MIT
- Verwendung in Qt: Used in XCB platform plugin if xcb-xinput was not present on the system during Qt configuration or -bundled-xcb-xinput switch was used. To force using xcb-xinput from the system, pass -no-bundled-xcb-xinput.
- Copyright: Copyright (C) 2001-2006 Bart Massey, Jamey Sharp, and Josh Triplett. / Copyright (C) 2006 Peter Hutterer / Copyright (C) 2013 Daniel Martin
- Fundstelle: qtbase/src/3rdparty/xcb/qt_attribution.json

## Data Compression Library (zlib)
- Lizenz: Zlib
- Verwendung in Qt: Optionally used in Qt Core and development tools. Configure with -system-zlib to avoid.
- Copyright: (C) 1995-2024 Jean-loup Gailly and Mark Adler
- Fundstelle: qtbase/src/3rdparty/zlib/qt_attribution.json

## QEventDispatcher on macOS
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in Qt Core on macOS.
- Copyright: Copyright (c) 2007-2008, Apple, Inc.
- Fundstelle: qtbase/src/corelib/kernel/qt_attribution.json

## Apache Tika MimeType Definitions
- Lizenz: Apache-2.0
- Verwendung in Qt: Qt Core uses a copy of the Apache Tika MimeType Definitions if shared-mime-info isn't installed on the system.
- Copyright: Copyright 2024 The Apache Software Foundation
- Fundstelle: qtbase/src/corelib/mimetypes/3rdparty/qt_attribution.json

## Unicode Character Database (UCD)
- Lizenz: Unicode-3.0
- Verwendung in Qt: Qt Core uses data obtained from UCD files for working with characters and strings.
- Copyright: Copyright (C) 1991-2022 Unicode, Inc.
- Fundstelle: qtbase/src/corelib/text/qt_attribution.json

## Unicode Common Locale Data Repository (CLDR)
- Lizenz: Unicode-3.0
- Verwendung in Qt: Used in Qt Core (QTimeZone, QLocale).
- Copyright: Copyright (C) 2004-2025 Unicode, Inc.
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
- Lizenz: FTL OR GPL-2.0-only
- Verwendung in Qt: Used in Qt GUI.
- Copyright: Copyright 2000-2016 by David Turner, Robert Wilhelm, and Werner Lemberg.
- Fundstelle: qtbase/src/gui/painting/qt_attribution.json

## Smooth Scaling Algorithm
- Lizenz: BSD-2-Clause AND Imlib2
- Verwendung in Qt: Used in Qt Gui (QImage::transformed() functions).
- Copyright: Copyright (C) 2004, 2005 Daniel M. Duley. / (C) Carsten Haitzler and various contributors. / (C) Willem Monsuwe <willem@stack.nl>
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
- Lizenz: Apache-2.0 OR MIT
- Verwendung in Qt: Used to dynamically generate the sources for the QVulkan(Device)Functions classes.
- Copyright: Copyright (c) 2015-2022 The Khronos Group Inc.
- Fundstelle: qtbase/src/gui/vulkan/qt_attribution.json

## Cocoa Platform Plugin
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Code used in the Qt Platform Abstraction (QPA) for macOS.
- Copyright: Copyright (c) 2007-2008, Apple, Inc.
- Fundstelle: qtbase/src/plugins/platforms/cocoa/qt_attribution.json

## WebGradients
- Lizenz: MIT
- Verwendung in Qt: Used in Qt GUI to provide presets for QGradient.
- Copyright: Copyright (c) 2017 itmeo
- Fundstelle: qtbase/util/gradientgen/qt_attribution.json

## TIFF Software Distribution (libtiff)
- Lizenz: libtiff
- Verwendung in Qt: Used in the qtiff image plugin if no system libtiff is found.
- Copyright: Copyright (c) 1988-1997 Sam Leffler Copyright (c) 1991-1997 Silicon Graphics, Inc.
- Fundstelle: qtimageformats/src/3rdparty/libtiff/qt_attribution.json

## WebP (libwebp)
- Lizenz: BSD-3-Clause
- Verwendung in Qt: Used in the qwebp image plugin if no system libwebp is found.
- Copyright: Copyright (c) 2010, Google Inc. All rights reserved.
- Fundstelle: qtimageformats/src/3rdparty/libwebp/qt_attribution.json

## XSVG
- Lizenz: HPND-sell-variant
- Verwendung in Qt: Used in the Qt SVG library.
- Copyright: Copyright 2002 USC/Information Sciences Institute
- Fundstelle: qtsvg/src/svg/qt_attribution.json

## Wayland KDE DBus Menu Protocol
- Lizenz: LGPL-2.1-or-later
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright 2017 David Edmundson
- Fundstelle: qtwayland/src/3rdparty/protocol/appmenu/qt_attribution.json

## Wayland Fractional Scale Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2022 Kenny Levinsen
- Fundstelle: qtwayland/src/3rdparty/protocol/fractional-scale/qt_attribution.json

## Wayland Fullscreen Shell Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin.
- Copyright: Copyright © 2016 Yong Bakos Copyright © 2015 Jason Ekstrand Copyright © 2015 Jonas Ådahl
- Fundstelle: qtwayland/src/3rdparty/protocol/fullscreen-shell/qt_attribution.json

## Wayland IVI Extension Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright (C) 2013 DENSO CORPORATION Copyright (c) 2013 BMW Car IT GmbH
- Fundstelle: qtwayland/src/3rdparty/protocol/ivi/qt_attribution.json

## Wayland Linux Dmabuf Unstable V1 Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor
- Copyright: Copyright © 2014, 2015 Collabora, Ltd.
- Fundstelle: qtwayland/src/3rdparty/protocol/linux-dmabuf/qt_attribution.json

## Wayland Pointer Gestures Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2015, 2016 Red Hat
- Fundstelle: qtwayland/src/3rdparty/protocol/pointer-gestures/qt_attribution.json

## Presentation Time Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor
- Copyright: Copyright © 2013, 2014 Collabora, Ltd.
- Fundstelle: qtwayland/src/3rdparty/protocol/presentation-time/qt_attribution.json

## Wayland Scaler Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor API
- Copyright: Copyright © 2013-2014 Collabora, Ltd.
- Fundstelle: qtwayland/src/3rdparty/protocol/scaler/qt_attribution.json

## Wayland Tablet Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright 2014 © Stephen "Lyude" Chandler Paul Copyright 2015-2016 © Red Hat, Inc.
- Fundstelle: qtwayland/src/3rdparty/protocol/tablet/qt_attribution.json

## Wayland Text Input Protocol v1
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2012, 2013 Intel Corporation
- Fundstelle: qtwayland/src/3rdparty/protocol/text-input/v1/qt_attribution.json

## Wayland Text Input Protocol v2
- Lizenz: HPND
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2012, 2013 Intel Corporation Copyright © 2015, 2016 Jan Arne Petersen
- Fundstelle: qtwayland/src/3rdparty/protocol/text-input/v2/qt_attribution.json

## Wayland Text Input Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2012, 2013 Intel Corporation Copyright © 2015, 2016 Jan Arne Petersen Copyright © 2017, 2018 Red Hat, Inc. Copyright © 2018 Purism SPC
- Fundstelle: qtwayland/src/3rdparty/protocol/text-input/v3/qt_attribution.json

## Wayland Viewporter Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor API
- Copyright: Copyright © 2013-2016 Collabora, Ltd.
- Fundstelle: qtwayland/src/3rdparty/protocol/viewporter/qt_attribution.json

## Wayland Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2008-2011 Kristian Høgsberg Copyright © 2010-2011 Intel Corporation Copyright © 2012-2013 Collabora, Ltd.
- Fundstelle: qtwayland/src/3rdparty/protocol/wayland/qt_attribution.json

## Wayland EGLStream Controller Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor
- Copyright: Copyright (c) 2017, NVIDIA CORPORATION. All rights reserved.
- Fundstelle: qtwayland/src/3rdparty/protocol/wl-eglstream/qt_attribution.json

## Wlr Data Control Unstable V1 Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2018 Simon Ser Copyright © 2019 Ivan Molodetskikht
- Fundstelle: qtwayland/src/3rdparty/protocol/wlr-data-control/qt_attribution.json

## Wayland Primary Selection Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2015, 2016 Red Hat
- Fundstelle: qtwayland/src/3rdparty/protocol/wp-primary-selection/qt_attribution.json

## Wayland xdg-activation Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2020 Aleix Pol Gonzalez &lt;aleixpol@kde.org&gt; Copyright © 2020 Carlos Garnacho &lt;carlosg@gnome.org&gt;
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-activation/qt_attribution.json

## Wayland xdg-decoration Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor API, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2018 Simon Ser
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-decoration/qt_attribution.json

## Wayland Dialog Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2023 Carlos Garnacho
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-dialog/qt_attribution.json

## Wayland XDG Foreign Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2015-2016 Red Hat Inc.
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-foreign/qt_attribution.json

## Wayland XDG Output Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor API, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2017 Red Hat Inc.
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-output/qt_attribution.json

## Wayland XDG Shell Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2008-2013 Kristian Høgsberg Copyright © 2013 Rafael Antognolli Copyright © 2013 Jasper St. Pierre Copyright © 2010-2013 Intel Corporation Copyright © 2015-2017 Samsung Electronics Co., Ltd Copyright © 2015-2017 Red Hat Inc.
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-shell/qt_attribution.json

## Wayland XDG System Bell Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2016, 2023 Red Hat
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-system-bell/qt_attribution.json

## Wayland xdg-toplevel-icon Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor API, and the Qt Wayland platform plugin.
- Copyright: Copyright © 2024 Matthias Klumpp 2024 David Edmundson
- Fundstelle: qtwayland/src/3rdparty/protocol/xdg-toplevel-icon/qt_attribution.json

## Wayland Color Management Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin.
- Copyright: Copyright 2019 Sebastian Wick Copyright 2019 Erwin Burema Copyright 2020 AMD Copyright 2020-2024 Collabora, Ltd. Copyright 2024 Xaver Hugl Copyright 2022-2025 Red Hat, Inc.
- Fundstelle: qtbase/src/3rdparty/wayland/protocols/color-management/qt_attribution.json

## Wayland Linux Dmabuf V1 Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland Compositor
- Copyright: Copyright © 2014, 2015 Collabora, Ltd.
- Fundstelle: qtbase/src/3rdparty/wayland/protocols/linux-dmabuf/qt_attribution.json

## Wayland Pointer Warp Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin
- Copyright: Copyright © 2024 Neal Gompa Copyright © 2024 Xaver Hugl Copyright © 2024 Matthias Klumpp Copyright © 2024 Vlad Zahorodnii
- Fundstelle: qtbase/src/3rdparty/wayland/protocols/pointer-warp/qt_attribution.json

## Wayland Session Management Protocol
- Lizenz: MIT
- Verwendung in Qt: Used in the Qt Wayland platform plugin.
- Copyright: Copyright 2018 Mike Blumenkrantz Copyright 2018 Samsung Electronics Co., Ltd Copyright 2018 Red Hat Inc.
- Fundstelle: qtbase/src/3rdparty/wayland/protocols/session-management/qt_attribution.json

## tl::expected
- Lizenz: CC0-1.0
- Verwendung in Qt: Available as a private type in all Qt modules
- Copyright: To the extent possible under law, Sy Brand has waived all copyright and related or neighboring rights to the expected library. This work is published from: United Kingdom.
- Fundstelle: qtbase/src/corelib/global/qt_attribution.json

## libdbus-1 headers
- Lizenz: AFL-2.1 OR GPL-2.0-or-later
- Verwendung in Qt: Qt D-Bus uses constants and typedefs from libdbus-1 headers.
- Copyright: Copyright (C) 2002, 2003 CodeFactory AB / Copyright (C) 2004, 2005 Red Hat, Inc.
- Fundstelle: qtbase/src/dbus/qt_attribution.json
