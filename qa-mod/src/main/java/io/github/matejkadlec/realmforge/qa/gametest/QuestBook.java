package io.github.matejkadlec.realmforge.qa.gametest;

import de.marhali.json5.Json5Object;
import dev.ftb.mods.ftbquests.quest.BaseQuestFile;
import dev.ftb.mods.ftbquests.quest.Chapter;
import dev.ftb.mods.ftbquests.quest.ChapterGroup;
import dev.ftb.mods.ftbquests.quest.Quest;
import dev.ftb.mods.ftbquests.quest.QuestObjectBase;
import dev.ftb.mods.ftbquests.quest.ServerQuestFile;
import dev.ftb.mods.ftbquests.quest.TeamData;
import dev.ftb.mods.ftbquests.quest.reward.ItemReward;
import dev.ftb.mods.ftbquests.quest.reward.Reward;
import dev.ftb.mods.ftbquests.quest.task.Task;
import io.github.matejkadlec.realmforge.qa.RealmforgeQa;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.ChapterExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.GroupExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.QuestExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.RewardExpectation;
import io.github.matejkadlec.realmforge.qa.generated.GeneratedQuestBookExpectations.TaskExpectation;
import java.io.IOException;
import java.io.InputStream;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Collection;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.resources.Identifier;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.server.packs.resources.Resource;
import org.apache.commons.io.FileUtils;

/**
 * Compares the quest book FTB Quests loaded with the pipeline's ({@link QuestGameTests}) and plays its quests for a
 * player ({@link QuestlineGameTests}). Every FTB Quests type of the QA mod's quest tests lives here, out of the GameTest
 * classes: the QA mod lists their declared methods when it is constructed ({@link QaGameTests}), which resolves the
 * types in their signatures, lambdas included, and the lean dev client ({@code -PleanClient}) runs without FTB Quests.
 * This class loads only when its test runs, in the GameTest server, which loads the pack's mods.
 */
final class QuestBook {
    private QuestBook() {
    }

    /** The book FTB Quests loaded is the pipeline's ({@link #assertBook}). */
    static void assertMatchesThePipeline(GameTestHelper helper) {
        helper.assertTrue(ServerQuestFile.exists(), "FTB Quests loaded no quest book");
        assertBook(helper, ServerQuestFile.getInstance(), GeneratedQuestBookExpectations.GROUPS,
                GeneratedQuestBookExpectations.CHAPTERS);
    }

    /**
     * FTB Quests reads the pipeline's sample book ({@code generate/quests.py}, {@code sample_book}) as the pipeline
     * means it. The book is read from a temporary folder into a quest file of its own, which nothing registers or
     * saves, so the server's book stays as it is.
     */
    static void assertReadsTheSampleBook(GameTestHelper helper) {
        assertBook(helper, loadSampleBook(helper), GeneratedQuestBookExpectations.SAMPLE_GROUPS,
                GeneratedQuestBookExpectations.SAMPLE_CHAPTERS);
    }

    private static ServerQuestFile loadSampleBook(GameTestHelper helper) {
        MinecraftServer server = helper.getLevel().getServer();
        try {
            Path folder = Files.createTempDirectory("realmforge-sample-quest-book");
            try {
                copySampleBook(helper, server, folder);
                ServerQuestFile file = new ServerQuestFile(server);
                file.readDataFull(folder, server.registryAccess());
                return file;
            } finally {
                FileUtils.deleteDirectory(folder.toFile());
            }
        } catch (IOException e) {
            throw new UncheckedIOException(e);
        }
    }

    private static void copySampleBook(GameTestHelper helper, MinecraftServer server, Path folder) throws IOException {
        String root = GeneratedQuestBookExpectations.SAMPLE_BOOK;
        Map<Identifier, Resource> files = server.getResourceManager().listResources(root,
                id -> id.getNamespace().equals(RealmforgeQa.MOD_ID));
        helper.assertFalse(files.isEmpty(), "the QA mod's data has no sample quest book");
        for (Map.Entry<Identifier, Resource> entry : files.entrySet()) {
            Path target = folder.resolve(entry.getKey().getPath().substring(root.length() + 1));
            Files.createDirectories(target.getParent());
            try (InputStream in = entry.getValue().open()) {
                Files.copy(in, target);
            }
        }
    }

    /**
     * The book has the expected groups after FTB Quests' default one, and the expected pages in the expected order,
     * each in its group and with its texts and quests, and each quest its dependencies, tasks and rewards, by id and
     * type, every kill and structure task with its target, every reward's team flag and auto-claim as FTB Quests
     * resolves them, and every item reward's item and count.
     */
    private static void assertBook(GameTestHelper helper, BaseQuestFile file, List<GroupExpectation> groups,
            List<ChapterExpectation> pages) {
        helper.assertValueEqual(file.getChapterGroups().stream().filter(group -> !group.isDefaultGroup())
                .map(group -> new GroupExpectation(group.getCodeString(), group.getRawTitle())).toList(), groups,
                "the loaded groups");
        List<Chapter> chapters = file.getAllChapters();
        helper.assertValueEqual(chapters.stream().map(chapter -> chapter.getCodeString()).toList(),
                pages.stream().map(ChapterExpectation::code).toList(), "the loaded chapters, in order");
        for (int i = 0; i < pages.size(); i++) {
            Chapter chapter = chapters.get(i);
            ChapterExpectation page = pages.get(i);
            ChapterGroup group = chapter.getGroup();
            helper.assertValueEqual(group.isDefaultGroup() ? "" : group.getCodeString(), page.group(),
                    page.id() + "'s group");
            helper.assertValueEqual(chapter.getRawTitle(), page.title(), page.id() + "'s title");
            helper.assertValueEqual(String.join("\n", chapter.getRawSubtitle()), page.subtitle(),
                    page.id() + "'s subtitle");
            Map<String, Quest> quests = byCode(chapter.getQuests());
            helper.assertValueEqual(quests.keySet(), page.quests().stream().map(QuestExpectation::code)
                    .collect(Collectors.toSet()), "the quests of " + page.id());
            for (QuestExpectation quest : page.quests()) {
                assertQuest(helper, quests.get(quest.code()), quest, file.holderLookup());
            }
        }
    }

    private static void assertQuest(GameTestHelper helper, Quest loaded, QuestExpectation quest,
            HolderLookup.Provider registries) {
        helper.assertValueEqual(loaded.isOptional(), quest.optional(), quest.id() + " optional");
        helper.assertValueEqual(loaded.canBeRepeated(), quest.repeatable(), quest.id() + " repeatable");
        helper.assertValueEqual(loaded.streamDependencies().map(object -> object.getCodeString()).sorted().toList(),
                quest.dependencies().stream().sorted().toList(), quest.id() + "'s dependencies");
        helper.assertValueEqual(loaded.getTasks().stream().map(task -> new TaskExpectation(task.getCodeString(),
                task.getType().getTypeForSerialization(), target(task, registries))).collect(Collectors.toSet()),
                Set.copyOf(quest.tasks()), quest.id() + "'s tasks");
        Map<String, Reward> rewards = byCode(loaded.getRewards());
        helper.assertValueEqual(rewards.keySet(), quest.rewards().stream().map(RewardExpectation::code)
                .collect(Collectors.toSet()), quest.id() + "'s rewards");
        for (RewardExpectation expected : quest.rewards()) {
            Reward reward = rewards.get(expected.code());
            String name = quest.id() + "'s reward " + expected.code();
            helper.assertValueEqual(reward.getType().getTypeForSerialization(), expected.type(), name + " type");
            helper.assertValueEqual(reward.isTeamReward(), expected.team(), name + " is a team reward");
            helper.assertValueEqual(reward.getAutoClaimType().getId(), expected.autoClaim(), name + " auto-claim");
            helper.assertValueEqual(reward instanceof ItemReward item
                    ? item.getCount() + " " + BuiltInRegistries.ITEM.getKey(item.getItem().getItem()) : "",
                    expected.target(), name + " item");
        }
    }

    /**
     * What a kill or structure task is about, a tag after {@code #}; empty for any other task. The tasks keep it
     * private, so this reads the data they would save: {@code KillTask} saves an entity type next to a tag, which then
     * decides.
     */
    private static String target(Task task, HolderLookup.Provider registries) {
        Json5Object data = new Json5Object();
        task.writeData(data, registries);
        return switch (task.getType().getTypeForSerialization()) {
            case "kill" -> data.has("entityTypeTag")
                    ? "#" + data.get("entityTypeTag").getAsString()
                    : data.get("entity").getAsString();
            case "structure" -> data.get("structure").getAsString();
            default -> "";
        };
    }

    /**
     * The sample book's quest shop (RLM-886) as one player uses it: the sample book in a quest file of its own, with the
     * progress of the player's team in it, which nothing saves.
     */
    static final class SampleShop {
        private final ServerPlayer player;
        private final ServerQuestFile file;
        private final TeamData data;

        SampleShop(GameTestHelper helper, ServerPlayer player) {
            this.player = player;
            this.file = loadSampleBook(helper);
            this.data = file.getTeamData(player).orElseThrow();
        }

        /** Whether the player sees the quest and may hand in what it takes. */
        boolean isOpen(String id) {
            Quest quest = quest(id);
            return quest.isVisible(data) && data.canStartTasks(quest);
        }

        boolean isCompleted(String id) {
            return data.isCompleted(quest(id));
        }

        /**
         * Hands in what the quest takes from the player's inventory, if the quest is open, and claims its rewards once
         * it is completed, as clicks on them do. Returns whether this completed the quest: a one-time purchase made
         * before is clicked again all the same, and gives nothing more.
         */
        boolean trade(String id) {
            Quest quest = quest(id);
            if (!isOpen(id)) {
                return false;
            }
            boolean boughtBefore = data.isCompleted(quest);
            ServerQuestFile.getInstance().withPlayerContext(player,
                    () -> List.copyOf(quest.getTasks()).forEach(task -> task.submitTask(data, player)));
            if (!data.isCompleted(quest)) {
                return false;
            }
            List.copyOf(quest.getRewards()).forEach(reward -> data.claimReward(player, reward, false));
            return !boughtBefore;
        }

        private Quest quest(String id) {
            return QuestBook.quest(file, GeneratedQuestBookExpectations.SAMPLE_CHAPTERS, id);
        }
    }

    /** Whether the player may work on the quest {@code realmforge:<id>}: every quest it depends on is completed. */
    static boolean isOpen(ServerPlayer player, String id) {
        return TeamData.get(player).canStartTasks(quest(id));
    }

    static boolean isCompleted(ServerPlayer player, String id) {
        return TeamData.get(player).isCompleted(quest(id));
    }

    /**
     * Submits every task of the quest, as a click on a checkmark and FTB Quests' own check of an advancement do: a task
     * whose condition does not hold stays undone.
     */
    static void submitTasks(ServerPlayer player, String id) {
        TeamData data = TeamData.get(player);
        ServerQuestFile.getInstance().withPlayerContext(player,
                () -> quest(id).getTasks().forEach(task -> task.submitTask(data, player)));
    }

    /**
     * Claims every reward of the completed quest, as FTB Quests does for a click on it ({@code ClaimRewardMessage}):
     * {@code TeamData} refuses one the player has claimed before.
     */
    static void claimRewards(ServerPlayer player, String id) {
        TeamData data = TeamData.get(player);
        if (!data.isCompleted(quest(id))) {
            throw new IllegalStateException(id + " is not completed: FTB Quests gives no reward yet");
        }
        quest(id).getRewards().forEach(reward -> data.claimReward(player, reward, false));
    }

    /** Takes the quest's completion and its tasks' progress back: the state of a quest the player has never done. */
    static void takeBack(ServerPlayer player, String id) {
        TeamData data = TeamData.get(player);
        quest(id).getTasks().forEach(task -> data.setProgress(task, 0));
        data.setCompleted(quest(id).id, null);
    }

    /** The ids of the quests on the page {@code realmforge:<page>}, without our namespace. */
    static List<String> questsOn(String page) {
        return GeneratedQuestBookExpectations.CHAPTERS.stream().filter(chapter -> chapter.id().equals("realmforge:" + page))
                .flatMap(chapter -> chapter.quests().stream())
                .map(quest -> quest.id().substring("realmforge:".length())).toList();
    }

    /** The id of the page a new player's book opens on ({@code QuestScreen}), without our namespace. */
    static String openingPage(ServerPlayer player) {
        String code = ServerQuestFile.getInstance().getFirstVisibleChapter(TeamData.get(player)).getCodeString();
        return GeneratedQuestBookExpectations.CHAPTERS.stream().filter(page -> page.code().equals(code)).findFirst()
                .orElseThrow().id().substring("realmforge:".length());
    }

    private static Quest quest(String id) {
        return quest(ServerQuestFile.getInstance(), GeneratedQuestBookExpectations.CHAPTERS, id);
    }

    private static Quest quest(ServerQuestFile file, List<ChapterExpectation> pages, String id) {
        String code = pages.stream().flatMap(page -> page.quests().stream())
                .filter(quest -> quest.id().equals("realmforge:" + id)).map(QuestExpectation::code).findFirst()
                .orElseThrow(() -> new IllegalStateException("the quest book has no quest " + id));
        return file.getQuest(Long.parseLong(code, 16));
    }

    private static <T extends QuestObjectBase> Map<String, T> byCode(Collection<T> objects) {
        // A lambda: QuestObjectBase::getCodeString would also name its static getCodeString(QuestObjectBase).
        return objects.stream().collect(Collectors.toMap(object -> object.getCodeString(), Function.identity()));
    }
}
