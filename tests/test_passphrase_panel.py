import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DISCORD_TOKEN", "dummy")

import discord

import main
from panels import get_passphrase, init_panel_table, save_passphrase


def click(custom_id, message_id=100):
    interaction = MagicMock()
    interaction.type = discord.InteractionType.component
    interaction.data = {"custom_id": custom_id}
    interaction.message.id = message_id
    interaction.guild = None
    interaction.response.send_message = AsyncMock()
    interaction.response.send_modal = AsyncMock()
    return interaction


class PassphrasePanelTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db = os.path.join(tmp.name, "test.db")
        init_panel_table(self.db)
        patcher = patch.object(main, "DB_PATH", self.db)
        patcher.start()
        self.addCleanup(patcher.stop)
        main.cooldowns.clear()

    def test_save_and_get(self):
        save_passphrase(self.db, 100, "a:b 合言葉")
        self.assertEqual(get_passphrase(self.db, 100), "a:b 合言葉")
        self.assertIsNone(get_passphrase(self.db, 101))

    async def test_click_loads_passphrase_from_db(self):
        save_passphrase(self.db, 100, "himitsu")
        interaction = click("auth_btn:1:none:none:pass")
        await main.on_button_click(interaction)
        modal = interaction.response.send_modal.await_args.args[0]
        self.assertEqual(modal.expected_passphrase, "himitsu")

    async def test_old_format_is_rejected(self):
        save_passphrase(self.db, 100, "himitsu")
        interaction = click("auth_btn:1:none:none:pass:himitsu")
        await main.on_button_click(interaction)
        interaction.response.send_modal.assert_not_awaited()
        interaction.response.send_message.assert_awaited_once()

    async def test_unknown_panel_is_rejected(self):
        interaction = click("auth_btn:1:none:none:pass")
        await main.on_button_click(interaction)
        interaction.response.send_modal.assert_not_awaited()

    async def test_new_panel_keeps_passphrase_out_of_custom_id(self):
        view = main.SetupView(1)
        view.target_role = MagicMock(id=5)
        view.auth_type = "passphrase"
        view.extra_text = "himitsu"
        interaction = MagicMock()
        interaction.channel.send = AsyncMock(return_value=MagicMock(id=200))
        interaction.response.edit_message = AsyncMock()
        await view.on_submit_btn(interaction)
        panel = interaction.channel.send.await_args.kwargs["view"]
        self.assertEqual(panel.children[0].custom_id, "auth_btn:5:none:none:pass")
        self.assertEqual(get_passphrase(self.db, 200), "himitsu")


if __name__ == "__main__":
    unittest.main()
