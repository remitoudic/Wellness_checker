=================
HR Wellness Check
=================

.. |badge1| image:: https://img.shields.io/badge/maturity-Beta-yellow.png
    :target: https://odoo-community.org/page/development-status
    :alt: Beta
.. |badge2| image:: https://img.shields.io/badge/licence-LGPL--3-blue.svg
    :target: http://www.gnu.org/licenses/lgpl-3.0-standalone.html
    :alt: License: LGPL-3
.. |badge3| image:: https://img.shields.io/badge/github-OCA/hr-lightgray.png?logo=github
    :target: https://github.com/OCA/hr/tree/18.0/hr_wellness_check
    :alt: OCA/hr

|badge1| |badge2| |badge3|

HR Wellness Check keeps HR in sync with their teams' emotional health through anonymous daily pulse checks.
It provides a high-level view of morale, identifying trends and potential burnout before it impacts productivity.

**Table of contents**

.. contents::
   :local:

Usage
=====

*   **Daily check-in**: employees are asked once a day, when they open Odoo. "Maybe Later" asks again next time, "Skip Today" waits until tomorrow. One response per person per day.
*   **Dashboard and reports**: only for users in the *Wellness Manager* group. Administrators are in this group by default.
*   **Anonymity**: responses store neither their author nor their exact time. A day's results stay hidden until 5 people have responded.
*   **Configuration**: Wellness Managers set the questions (the first three active ones are asked) and the minimum number of responses, at least 3.

Changelog
=========

18.0.1.6.1
----------

* Responses are anonymous: no author or time is stored. Upgrading permanently
  deletes this data from existing responses.
* The daily popup works in Odoo 18.
* The dashboard and reports are for Wellness Managers only.
* Results are hidden below a minimum number of responses.
* Sentiment is based on the mood score alone.
* Questions are kept on upgrade and stored with each response.

18.0.1.0.0
----------

* First version for Odoo 18.0.

Contributors
============

*   Remi Toudic <remitoudic@gmail.com>

Maintainers
-----------

This module is maintained by the OCA.

.. image:: https://odoo-community.org/logo.png
   :alt: Odoo Community Association
   :target: https://odoo-community.org

OCA, or the Odoo Community Association, is a nonprofit organization whose
mission is to support the collaborative development of Odoo features and
promote its widespread use.

This module is part of the `OCA/hr <https://github.com/OCA/hr/tree/18.0/hr_wellness_check>`_ project on GitHub.

You are welcome to contribute. To learn how please visit https://odoo-community.org/page/Contribute.
