STYLESHEET = """
/* ================================
   GLOBAL
================================ */

QMainWindow, QWidget {
    background-color: #101116;
    color: #E8E6ED;
    font-family: Segoe UI;
    font-size: 10pt;
}

QToolTip {
    background-color: #25232E;
    color: #F2F0F8;
    border: 1px solid #494554;
    padding: 5px;
}

/* ================================
   SIDEBAR
================================ */

#sidebar {
    background-color: #17161D;
    border-right: 1px solid #292832;
}

#brand {
    font-size: 21pt;
    font-weight: 800;
    color: #F2F0F8;
    padding: 6px 2px;
}

#sideCaption {
    font-size: 8pt;
    color: #777787;
    padding: 4px 2px;
}

#newChatButton {
    background-color: #272631;
    border: 1px solid #343440;
    border-radius: 9px;
    padding: 12px;
    text-align: left;
    color: #EAE8F0;
}

#newChatButton:hover {
    background-color: #343341;
    border: 1px solid #484654;
}

#newChatButton:pressed {
    background-color: #22212A;
}

#sideNavButton {
    background-color: transparent;
    border: none;
    border-radius: 7px;
    text-align: left;
    padding: 10px;
    color: #A7A5B5;
}

#sideNavButton:hover {
    background-color: #24232B;
    color: #FFFFFF;
}

#historyPlaceholder {
    color: #666675;
    padding: 8px 4px;
    font-size: 9pt;
}

#sideFooter {
    color: #686776;
    font-size: 8pt;
    padding: 8px 2px;
}

/* ================================
   CONVERSATION SEARCH
================================ */

#historySearch {
    background-color: #202029;
    border: 1px solid #353440;
    border-radius: 8px;
    padding: 9px;
    color: #ECEAF2;
}

#historySearch:focus {
    border: 1px solid #7562C6;
}

#historySearch::placeholder {
    color: #777582;
}

/* ================================
   CONVERSATION HISTORY
================================ */

#historyButton {
    background-color: transparent;
    color: #AAA8B7;
    border: none;
    border-radius: 7px;
    padding: 9px;
    text-align: left;
}

#historyButton:hover {
    background-color: #292832;
    color: #FFFFFF;
}

#deleteChatButton {
    background-color: transparent;
    color: #777582;
    border: none;
    border-radius: 6px;
}

#deleteChatButton:hover {
    background-color: #512D35;
    color: #FFB6B6;
}

#deleteChatButton:pressed {
    background-color: #6B3542;
}

/* ================================
   HEADER
================================ */

#header {
    background-color: #131219;
    border-bottom: 1px solid #272630;
}

#headerTitle {
    font-size: 11pt;
    font-weight: 600;
    color: #F0EEF5;
}

#statusLabel {
    color: #79C99B;
    font-size: 9pt;
}

/* ================================
   WELCOME SCREEN
================================ */

#welcomeTitle {
    font-size: 26pt;
    font-weight: 700;
    color: #F0EEF5;
    padding-bottom: 8px;
}

#welcomeSubtitle {
    color: #92909F;
    font-size: 11pt;
}

/* ================================
   CHAT MESSAGES
================================ */

#userMessageFrame {
    background-color: #302D3C;
    border: 1px solid #403B50;
    border-radius: 14px;
}

#assistantMessageFrame {
    background-color: #19181F;
    border: 1px solid #2B2A34;
    border-radius: 14px;
}

#messageRole {
    color: #B5A6F4;
    font-size: 9pt;
    font-weight: 600;
}

#messageBody {
    color: #E9E7EF;
    font-size: 10pt;
}

#messageTimestamp {
    color: #797785;
    font-size: 8pt;
}

/* ================================
   INPUT AREA
================================ */

#inputContainer {
    background-color: #101116;
}

#chatInput {
    background-color: #1B1A22;
    border: 1px solid #34333E;
    border-radius: 13px;
    padding: 12px;
    color: #F1EFF7;
    selection-background-color: #6553B8;
}

#chatInput:focus {
    border: 1px solid #7866C9;
}

#chatInput::placeholder {
    color: #777582;
}

#sendButton {
    background-color: #7562C6;
    color: #FFFFFF;
    font-weight: 600;
    border: none;
    border-radius: 11px;
    padding: 10px;
}

#sendButton:hover {
    background-color: #8875D9;
}

#sendButton:pressed {
    background-color: #5C4BA8;
}

#sendButton:disabled {
    background-color: #393442;
    color: #777582;
}

#disclaimer {
    font-size: 8pt;
    color: #747280;
}

/* ================================
   SCROLLBARS
================================ */

QScrollArea {
    border: none;
    background-color: transparent;
}

QScrollBar:vertical {
    background: #15141A;
    width: 8px;
    margin: 0px;
    border: none;
}

QScrollBar::handle:vertical {
    background: #3A3945;
    border-radius: 4px;
    min-height: 25px;
}

QScrollBar::handle:vertical:hover {
    background: #575463;
}

QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {
    height: 0px;
    border: none;
}

QScrollBar:horizontal {
    background: #15141A;
    height: 8px;
    border: none;
}

QScrollBar::handle:horizontal {
    background: #3A3945;
    border-radius: 4px;
    min-width: 25px;
}

QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {
    width: 0px;
    border: none;
}

/* ================================
   BUTTON INTERACTIONS
================================ */

QPushButton {
    outline: none;
}

QPushButton:hover {
    cursor: pointer;
}
"""