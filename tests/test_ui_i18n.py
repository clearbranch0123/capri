import os
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from capri.core.config import AppConfig
from capri.core.emotions import EmotionEngine
from capri.ui.avatar_popover import CapriAvatarQuickPopover
from capri.ui.dashboard import CapriRelicDashboard
from capri.ui.i18n import format_active_tools, format_facts, format_rounds, resolve_ui_lang, tr_ui
from capri.ui.quick_ask import CapriQuickAskBar


def _ensure_app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    return QApplication.instance() or QApplication([])


def test_i18n_defaults_to_ru_and_honors_en():
    cfg = AppConfig()
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("CAPRI_UI_LANG", None)
        assert resolve_ui_lang(cfg) == "ru"
        assert tr_ui("Память", "Memory", cfg) == "Память"
        assert format_rounds(1, config=cfg) == "1 раунд"
        assert format_facts(0, config=cfg) == "0 фактов"
        assert format_facts(1, config=cfg) == "1 факт"
        assert format_facts(2, 1, config=cfg) == "2 факта (+1)"
        assert format_facts(5, config=cfg) == "5 фактов"
        assert format_facts(11, config=cfg) == "11 фактов"

        cfg.ui.language = "en"
        assert resolve_ui_lang(cfg) == "en"
        assert tr_ui("Память", "Memory", cfg) == "Memory"
        assert format_rounds(1, config=cfg) == "1 turn"
        assert format_rounds(3, config=cfg) == "3 turns"
        assert format_facts(2, 1, config=cfg) == "2 facts (+1)"
        assert format_active_tools(47, config=cfg) == "47 active"


def test_widgets_render_english_when_ui_lang_en(tmp_path):
    _ensure_app()
    emo = EmotionEngine(file_path=tmp_path / "emotion.json")
    emo.trust = 48
    assert emo.get_relationship_stage_label("en") == "Trusted Partner ⚡"
    assert emo.get_relationship_stage_label("ru") == "Проверенный напарник ⚡"

    cfg = AppConfig()
    cfg.ui.language = "en"
    with (
        patch.dict(os.environ, {"CAPRI_UI_LANG": "en"}),
        patch("capri.ui.dashboard.load_config", return_value=cfg),
        patch("capri.ui.dashboard.EmotionEngine", return_value=emo),
    ):
        pop = CapriAvatarQuickPopover(None)
        assert pop.btn_quick_ask.text() == "⚡ Quick Ask"
        assert pop.pose_buttons["perch"].text() == "Perch"
        pop.close()

        qa = CapriQuickAskBar(None)
        assert "Ask Capri" in qa.input_edit.placeholderText()
        assert qa.btn_copy.text() == "Copy"
        qa.close()

        relic = CapriRelicDashboard(None)
        assert relic.lbl_stage_line.text() == "Trusted Partner ⚡"
        assert "Online," in relic.lbl_quote.text()
        relic.close()


def test_cyberdeck_lang_button_and_settings_dialogs(tmp_path):
    _ensure_app()
    from capri.core.memory import MemoryStore
    from capri.core.sessions import SessionManager
    from capri.ui.cyberdeck import CapriCyberdeckWindow, CapriFirstRunWizard, CapriProviderSettingsDialog

    cfg = AppConfig()
    cfg.ui.language = "ru"
    cfg.voice.wake_word_enabled = False
    cfg.ui.avatar_enabled = False

    with (
        patch.dict(os.environ, {}, clear=False),
        patch("capri.ui.cyberdeck.notify_avatar", return_value=True),
        patch("capri.ui.cyberdeck.send_avatar_control", return_value=True),
    ):
        os.environ.pop("CAPRI_UI_LANG", None)
        deck = CapriCyberdeckWindow(config=cfg)
        deck.agent.session_manager = SessionManager(db_path=tmp_path / "s.db")
        deck.agent.memory_store = MemoryStore(file_path=tmp_path / "m.json")
        assert deck.btn_lang_toggle.text() == "RU"
        assert deck.btn_new_session.text() == "Новый чат"

        # 1-click sidebar dock toggle switches RU -> EN live
        deck.btn_lang_toggle.click()
        assert deck.config.ui.language == "en"
        assert deck.btn_lang_toggle.text() == "EN"
        assert deck.btn_new_session.text() == "New Chat"

        # 1-click back EN -> RU
        deck.btn_lang_toggle.click()
        assert deck.config.ui.language == "ru"
        assert deck.btn_lang_toggle.text() == "RU"
        assert deck.btn_new_session.text() == "Новый чат"

        # Provider Settings dialog & First-Run Wizard expose combo_ui_lang
        dlg_settings = CapriProviderSettingsDialog(cfg, deck)
        assert dlg_settings.combo_ui_lang.findData("en") >= 0
        dlg_settings.close()

        dlg_wizard = CapriFirstRunWizard(cfg, deck)
        assert dlg_wizard.combo_ui_lang.findData("en") >= 0
        dlg_wizard.close()
        deck.close()

        pop = CapriAvatarQuickPopover(None)
        pop.set_language("en")
        assert pop.btn_quick_ask.text() == "⚡ Quick Ask"
        pop.set_language("ru")
        assert pop.btn_quick_ask.text() == "⚡ Быстрый вопрос"
        pop.close()


def test_cold_restart_saved_english_config_without_env_var(tmp_path):
    """Saved `ui.language: en` in config must apply to Cyberdeck, Quick Ask, and Avatar Popover on cold start."""
    _ensure_app()
    from capri.core.memory import MemoryStore
    from capri.core.sessions import SessionManager
    from capri.ui.cyberdeck import CapriCyberdeckWindow

    saved_cfg = AppConfig()
    saved_cfg.ui.language = "en"
    saved_cfg.voice.wake_word_enabled = False
    saved_cfg.ui.avatar_enabled = False

    with (
        patch.dict(os.environ, {}, clear=False),
        patch("capri.core.config.load_config", return_value=saved_cfg),
        patch("capri.ui.cyberdeck.load_config", return_value=saved_cfg),
        patch("capri.ui.dashboard.load_config", return_value=saved_cfg),
        patch("capri.ui.cyberdeck.notify_avatar", return_value=True),
        patch("capri.ui.cyberdeck.send_avatar_control", return_value=True),
    ):
        os.environ.pop("CAPRI_UI_LANG", None)
        assert resolve_ui_lang() == "en"

        pop = CapriAvatarQuickPopover(None)
        assert pop.btn_quick_ask.text() == "⚡ Quick Ask"
        pop.close()

        deck = CapriCyberdeckWindow(config=None)
        deck.agent.session_manager = SessionManager(db_path=tmp_path / "cold_s.db")
        deck.agent.memory_store = MemoryStore(file_path=tmp_path / "cold_m.json")
        qa = deck._ensure_quick_ask_bar()
        assert "Ask Capri" in qa.input_edit.placeholderText()
        assert qa.btn_copy.text() == "Copy"
        qa.close()

        # WelcomeCanvas 4 cards and Settings Dialog must be 100% English when ui.language == "en"
        deck._refresh_welcome_canvas(context="startup")
        card_texts = [b.text() for b in deck.welcome_canvas.suggestion_buttons]
        assert any("Look at Screen" in t for t in card_texts)
        assert any("System Status" in t and "&&" in t for t in card_texts)
        assert any("Memory Bank" in t and "&&" in t for t in card_texts)
        assert any("Working Context" in t and "&&" in t for t in card_texts)

        from capri.ui.deck.settings_dialog import CapriProviderSettingsDialog
        dlg = CapriProviderSettingsDialog(saved_cfg, deck)
        try:
            assert "Core, Voice, Vision" in dlg.windowTitle()
            assert dlg.tabs.tabText(0) == "LLM Core"
            assert dlg.tabs.tabText(1) == "Voice & Audio"
            assert dlg.tabs.tabText(2) == "Vision & API"
            assert dlg.tabs.tabText(3) == "Interface & Security"
            assert dlg.btn_save.text() == "Apply & Save"
            assert "Enable Capri desktop avatar" in dlg.chk_avatar_enabled.text()
        finally:
            dlg.close()
        deck.close()
