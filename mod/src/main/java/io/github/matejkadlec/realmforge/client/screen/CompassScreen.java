package io.github.matejkadlec.realmforge.client.screen;

import io.github.matejkadlec.realmforge.client.screen.CompassList.Group;
import io.github.matejkadlec.realmforge.client.screen.CompassList.Place;
import io.github.matejkadlec.realmforge.client.screen.CompassList.Row;
import io.github.matejkadlec.realmforge.generated.GeneratedTexts;
import io.github.matejkadlec.realmforge.world.WorldRegistries;
import io.github.matejkadlec.realmforge.world.compass.CompassComponents;
import io.github.matejkadlec.realmforge.world.compass.CompassGoal;
import io.github.matejkadlec.realmforge.world.compass.CompassTarget;
import io.github.matejkadlec.realmforge.world.compass.StructureGroup;
import io.github.matejkadlec.realmforge.world.compass.WayfarersCompass;
import io.github.matejkadlec.realmforge.world.compass.WorldStructure;
import io.github.matejkadlec.realmforge.world.compass.net.ClearCompassPayload;
import io.github.matejkadlec.realmforge.world.compass.net.OpenCompassPayload;
import io.github.matejkadlec.realmforge.world.compass.net.SearchPlacePayload;
import java.util.ArrayList;
import java.util.List;
import java.util.Objects;
import javax.annotation.Nullable;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphicsExtractor;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.components.EditBox;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.KeyEvent;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.client.resources.language.I18n;
import net.minecraft.client.resources.sounds.SimpleSoundInstance;
import net.minecraft.core.Registry;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.util.Mth;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.network.ClientPacketDistributor;
import org.lwjgl.glfw.GLFW;

/**
 * The Wayfarer's Compass's window (RLM-319, architecture 15.7): the groups on the left filter the places on the right,
 * and what is typed narrows them further ({@link CompassList}). Find searches for the nearest of the line picked, a
 * double click or Enter does the same, and the window closes; the first line of a group stands for all of it. The line
 * the compass points at is teal, as its needle is; picked again, it can be searched past with Find Another. The server
 * sent which places the dimension can hold, and it checks whatever the window asks for.
 */
public final class CompassScreen extends Screen {
    private static final int WIDTH = 330;
    private static final int HEIGHT = 226;
    private static final int MARGIN = 8;
    private static final int PADDING = 8;
    private static final int HEADING = 16;
    private static final int GROUPS_WIDTH = 116;
    private static final int GROUP_ROW = 16;
    private static final int ROW = 13;
    private static final int SEARCH_HEIGHT = 16;
    private static final int BUTTON_HEIGHT = 18;
    private static final int GAP = 6;
    private static final int SCROLL_BAR = 4;
    private static final int MAX_TYPED = 40;

    /** The character sheet's panel, so our windows look alike. */
    private static final int PANEL = 0xFF141414;
    private static final int PANEL_BORDER = 0xFF4A4A4A;
    private static final int INNER_PANEL = 0xFF1F1F1F;
    private static final int TITLE = 0xFFFFFFFF;
    private static final int TEXT = 0xFFD8D8D8;
    private static final int COUNT = 0xFF8A8A8A;
    private static final int POINTED_AT = 0xFF52B2A2;
    private static final int PICKED = 0xFF3A4660;
    private static final int HOVERED = 0x20FFFFFF;
    private static final int THUMB = 0xFF6A6A6A;

    /** The group picked last, kept while the game runs; null shows all. */
    @Nullable
    private static Identifier group;

    private final CompassList list;
    private List<Row> rows = List.of();
    private int scroll;
    private boolean draggingThumb;
    private double thumbGrab;
    @Nullable
    private CompassGoal picked;

    private Area panel = new Area(0, 0, 0, 0);
    private Area groupsArea = panel;
    private Area rowsArea = panel;
    private EditBox search;
    private Button find;
    private Button another;
    private Button clear;

    private CompassScreen(CompassList list, @Nullable CompassGoal pointedAt) {
        super(Component.translatable(GeneratedTexts.GUI_COMPASS));
        this.list = list;
        this.picked = pointedAt;
        if (list.groups().stream().noneMatch(each -> each.id().equals(group))) {
            group = null;
        }
    }

    /** Opens the window; called by the payload's handler on the main thread. */
    public static void open(OpenCompassPayload payload) {
        Minecraft minecraft = Minecraft.getInstance();
        if (minecraft.level != null && minecraft.player != null && minecraft.screen == null) {
            CompassTarget target = WayfarersCompass.heldBy(minecraft.player).get(CompassComponents.TARGET);
            minecraft.setScreen(new CompassScreen(listOf(minecraft.level.registryAccess(), payload.places()),
                    target == null ? null : target.goal()));
        }
    }

    private static CompassList listOf(RegistryAccess registries, List<Identifier> here) {
        Registry<WorldStructure> structures = registries.lookupOrThrow(WorldRegistries.WORLD_STRUCTURE);
        Registry<StructureGroup> structureGroups = registries.lookupOrThrow(WorldRegistries.STRUCTURE_GROUP);
        List<Place> places = new ArrayList<>();
        for (Identifier id : here) {
            structures.getOptional(id).ifPresent(place ->
                    places.add(new Place(id, I18n.get(place.title()), place.group())));
        }
        return new CompassList(structureGroups.entrySet().stream().map(entry -> new Group(
                entry.getKey().identifier(), I18n.get(entry.getValue().name()), entry.getValue().order(),
                entry.getValue().icon())).toList(), places);
    }

    @Override
    protected void init() {
        int panelWidth = Math.min(WIDTH, width - 2 * MARGIN);
        int panelHeight = Math.min(HEIGHT, height - 2 * MARGIN);
        panel = new Area((width - panelWidth) / 2, (height - panelHeight) / 2, panelWidth, panelHeight);
        int top = panel.y() + PADDING + HEADING;
        int bottom = panel.bottom() - PADDING;
        groupsArea = new Area(panel.x() + PADDING, top, GROUPS_WIDTH, bottom - top);
        int left = groupsArea.right() + GAP;
        int right = panel.right() - PADDING;
        int buttons = bottom - BUTTON_HEIGHT;
        rowsArea = new Area(left, top + SEARCH_HEIGHT + 4, right - left, buttons - GAP - top - SEARCH_HEIGHT - 4);

        String typed = search == null ? "" : search.getValue();
        Component hint = Component.translatable(GeneratedTexts.GUI_COMPASS_SEARCH);
        search = addRenderableWidget(new EditBox(font, left, top, right - left, SEARCH_HEIGHT, hint));
        search.setHint(hint.copy().withStyle(EditBox.SEARCH_HINT_STYLE));
        search.setMaxLength(MAX_TYPED);
        search.setValue(typed);
        search.setResponder(text -> refill());

        int findWidth = 40;
        int clearWidth = 40;
        find = addRenderableWidget(button(GeneratedTexts.GUI_COMPASS_FIND, right - findWidth, buttons, findWidth,
                () -> search(false)));
        clear = addRenderableWidget(button(GeneratedTexts.GUI_COMPASS_CLEAR, left, buttons, clearWidth, () ->
                ClientPacketDistributor.sendToServer(ClearCompassPayload.INSTANCE)));
        another = addRenderableWidget(button(GeneratedTexts.GUI_COMPASS_FIND_ANOTHER, left + clearWidth + 3, buttons,
                right - findWidth - 3 - (left + clearWidth + 3), () -> search(true)));
        refill();
        showPicked();
        updateButtons();
    }

    private Button button(String text, int x, int y, int buttonWidth, Runnable onPress) {
        return Button.builder(Component.translatable(text), pressed -> onPress.run())
                .bounds(x, y, buttonWidth, BUTTON_HEIGHT).build();
    }

    @Override
    protected void setInitialFocus() {
        setInitialFocus(search);
    }

    @Override
    public void tick() {
        updateButtons();
    }

    private void updateButtons() {
        CompassTarget target = target();
        find.active = picked != null;
        another.active = picked != null && target != null && picked.equals(target.goal());
        clear.active = target != null;
    }

    @Nullable
    private CompassTarget target() {
        return minecraft.player == null ? null
                : WayfarersCompass.heldBy(minecraft.player).get(CompassComponents.TARGET);
    }

    /** Lists again what fits the group and the text, and keeps the line picked while it is still there. */
    private void refill() {
        rows = list.rows(group, search.getValue(), title -> I18n.get(GeneratedTexts.GUI_COMPASS_NEAREST, title));
        if (rows.stream().noneMatch(row -> row.goal().equals(picked))) {
            picked = null;
        }
        scroll = Mth.clamp(scroll, 0, bar().maxScroll());
    }

    private void showPicked() {
        for (int row = 0; row < rows.size(); row++) {
            if (rows.get(row).goal().equals(picked)) {
                int visible = visibleRows();
                scroll = Mth.clamp(scroll, Math.max(0, row - visible + 1), Math.min(row, bar().maxScroll()));
            }
        }
    }

    private void pickGroup(@Nullable Identifier chosen) {
        group = chosen;
        scroll = 0;
        refill();
        updateButtons();
    }

    private void search(boolean past) {
        if (picked != null) {
            ClientPacketDistributor.sendToServer(new SearchPlacePayload(picked, past));
            onClose();
        }
    }

    private int visibleRows() {
        return Math.max(1, rowsArea.height() / ROW);
    }

    /** Where the group on {@code line} stands; 0 is All Places. */
    public Area groupArea(int line) {
        return new Area(groupsArea.x(), groupsArea.y() + line * GROUP_ROW, groupsArea.width(), GROUP_ROW);
    }

    /** Where the visible row on {@code line} of the list stands. */
    public Area rowArea(int line) {
        int right = bar().shown() ? barArea().x() - 1 : rowsArea.right();
        return new Area(rowsArea.x(), rowsArea.y() + line * ROW, right - rowsArea.x(), ROW);
    }

    private ScrollBar bar() {
        return new ScrollBar(rowsArea.y(), rowsArea.height(), rows.size(), visibleRows());
    }

    private Area barArea() {
        return new Area(rowsArea.right() - SCROLL_BAR, rowsArea.y(), SCROLL_BAR, rowsArea.height());
    }

    /** The index of the line under the position, or -1. */
    private int rowAt(double x, double y) {
        if (!rowsArea.contains(x, y) || bar().shown() && barArea().contains(x, y)) {
            return -1;
        }
        int row = (int) (y - rowsArea.y()) / ROW;
        return row < visibleRows() && scroll + row < rows.size() ? scroll + row : -1;
    }

    /** The line of the groups under the position: 0 is All Places, or -1. */
    private int groupAt(double x, double y) {
        int row = groupsArea.contains(x, y) ? (int) (y - groupsArea.y()) / GROUP_ROW : -1;
        return row <= list.groups().size() ? row : -1;
    }

    @Override
    public boolean keyPressed(KeyEvent event) {
        if ((event.isUp() || event.isDown()) && !rows.isEmpty()) {
            int at = -1;
            for (int row = 0; row < rows.size(); row++) {
                if (rows.get(row).goal().equals(picked)) {
                    at = row;
                }
            }
            int next = at < 0 ? 0 : Mth.clamp(at + (event.isDown() ? 1 : -1), 0, rows.size() - 1);
            picked = rows.get(next).goal();
            showPicked();
            updateButtons();
            return true;
        }
        if (event.isConfirmation() && getFocused() == search) {
            // What was typed names one place at the top of the list more often than not.
            if (picked == null && !rows.isEmpty() && !search.getValue().isBlank()) {
                picked = rows.getFirst().goal();
            }
            search(false);
            return true;
        }
        return super.keyPressed(event);
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        if (event.button() == GLFW.GLFW_MOUSE_BUTTON_LEFT) {
            int chosen = groupAt(event.x(), event.y());
            if (chosen >= 0) {
                click();
                pickGroup(chosen == 0 ? null : list.groups().get(chosen - 1).id());
                return true;
            }
            int row = rowAt(event.x(), event.y());
            if (row >= 0) {
                CompassGoal goal = rows.get(row).goal();
                boolean again = doubleClick && goal.equals(picked);
                picked = goal;
                click();
                updateButtons();
                if (again) {
                    search(false);
                }
                return true;
            }
            if (bar().shown() && barArea().contains(event.x(), event.y())) {
                boolean onThumb = bar().onThumb(event.y(), scroll);
                thumbGrab = onThumb ? event.y() - bar().thumbTop(scroll) : bar().thumbHeight() / 2.0;
                draggingThumb = true;
                scroll = bar().scrollFor(event.y() - thumbGrab);
                return true;
            }
        }
        return super.mouseClicked(event, doubleClick);
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        if (draggingThumb) {
            scroll = bar().scrollFor(event.y() - thumbGrab);
            return true;
        }
        return super.mouseDragged(event, dx, dy);
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent event) {
        draggingThumb = false;
        return super.mouseReleased(event);
    }

    @Override
    public boolean mouseScrolled(double x, double y, double scrollX, double scrollY) {
        if (rowsArea.contains(x, y)) {
            scroll = Mth.clamp(scroll - (int) Math.signum(scrollY) * 3, 0, bar().maxScroll());
            return true;
        }
        return super.mouseScrolled(x, y, scrollX, scrollY);
    }

    private void click() {
        minecraft.getSoundManager().play(SimpleSoundInstance.forUI(SoundEvents.UI_BUTTON_CLICK, 1.0F));
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }

    @Override
    public boolean isInGameUi() {
        return true;
    }

    /** The panel, under the widgets. */
    @Override
    public void extractBackground(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float a) {
        super.extractBackground(graphics, mouseX, mouseY, a);
        graphics.fill(panel.x(), panel.y(), panel.right(), panel.bottom(), PANEL);
        graphics.outline(panel.x(), panel.y(), panel.width(), panel.height(), PANEL_BORDER);
        graphics.fill(groupsArea.x(), groupsArea.y(), groupsArea.right(), groupsArea.bottom(), INNER_PANEL);
        graphics.fill(rowsArea.x(), rowsArea.y(), rowsArea.right(), rowsArea.bottom(), INNER_PANEL);
    }

    @Override
    public void extractRenderState(GuiGraphicsExtractor graphics, int mouseX, int mouseY, float a) {
        super.extractRenderState(graphics, mouseX, mouseY, a);
        graphics.centeredText(font, title, panel.centerX(), panel.y() + PADDING, TITLE);
        drawGroups(graphics, groupAt(mouseX, mouseY));
        drawRows(graphics, rowAt(mouseX, mouseY));
    }

    private void drawGroups(GuiGraphicsExtractor graphics, int hovered) {
        for (int line = 0; line <= list.groups().size(); line++) {
            Area area = groupArea(line);
            if (area.bottom() > groupsArea.bottom()) {
                return;
            }
            Group shown = line == 0 ? null : list.groups().get(line - 1);
            Identifier id = shown == null ? null : shown.id();
            shade(graphics, area, Objects.equals(id, group), line == hovered);
            ItemStack icon = shown == null ? WayfarersCompass.heldBy(minecraft.player)
                    : new ItemStack(BuiltInRegistries.ITEM.getValue(shown.icon()));
            graphics.pose().pushMatrix();
            graphics.pose().translate(area.x() + 2, area.y() + 2);
            graphics.pose().scale(0.75F);
            graphics.fakeItem(icon, 0, 0);
            graphics.pose().popMatrix();
            int text = area.y() + (GROUP_ROW - 8) / 2;
            graphics.text(font, shown == null ? I18n.get(GeneratedTexts.GUI_COMPASS_ALL) : shown.title(),
                    area.x() + 17, text, TEXT, false);
            String count = Integer.toString(list.count(id));
            graphics.text(font, count, area.right() - 4 - font.width(count), text, COUNT, false);
        }
    }

    private void drawRows(GuiGraphicsExtractor graphics, int hovered) {
        ScrollBar bar = bar();
        if (rows.isEmpty()) {
            graphics.centeredText(font, Component.translatable(GeneratedTexts.GUI_COMPASS_NO_MATCH),
                    rowsArea.centerX(), rowsArea.y() + 6, COUNT);
        }
        CompassTarget target = target();
        for (int line = 0; line < visibleRows() && scroll + line < rows.size(); line++) {
            Row row = rows.get(scroll + line);
            Area area = rowArea(line);
            shade(graphics, area, row.goal().equals(picked), scroll + line == hovered);
            boolean pointedAt = target != null && row.goal().equals(target.goal());
            graphics.text(font, row.title(), area.x() + 4, area.y() + 3,
                    pointedAt ? POINTED_AT : row.goal().wholeGroup() ? TITLE : TEXT, false);
        }
        if (bar.shown()) {
            int top = bar.thumbTop(scroll);
            graphics.fill(barArea().x(), top, barArea().right(), top + bar.thumbHeight(), THUMB);
        }
    }

    private static void shade(GuiGraphicsExtractor graphics, Area area, boolean chosen, boolean hovered) {
        if (chosen) {
            graphics.fill(area.x(), area.y(), area.right(), area.bottom(), PICKED);
        } else if (hovered) {
            graphics.fill(area.x(), area.y(), area.right(), area.bottom(), HOVERED);
        }
    }
}
