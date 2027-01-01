package io.github.matejkadlec.realmforge.world.compass;

import io.github.matejkadlec.realmforge.world.WorldRegistries;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import net.minecraft.core.Holder;
import net.minecraft.core.Registry;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.biome.Biome;
import net.minecraft.world.level.chunk.ChunkGeneratorStructureState;
import net.minecraft.world.level.levelgen.structure.Structure;
import net.minecraft.world.level.levelgen.structure.StructureSet;
import net.minecraft.world.level.levelgen.structure.placement.ConcentricRingsStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.RandomSpreadStructurePlacement;
import net.minecraft.world.level.levelgen.structure.placement.StructurePlacement;

/**
 * Which places a dimension can hold and where its structure placements may start them (architecture 15.7). What a
 * dimension holds is read from its world generator: a structure counts when one of its structure sets places it there
 * and one of its biomes exists there. So another data pack's structure shows up as soon as it joins a place's tag, and a
 * structure Structurify switched off never does, because Structurify takes it out of its set.
 */
final class CompassPlaces {
    private CompassPlaces() {
    }

    /** The structures of one set that a search looks for, each with the place it stands for. */
    record Wanted(StructurePlacement placement, Map<Holder<Structure>, Identifier> places) {
    }

    /** The places {@code level} can hold, in the order of their ids, each with its structures there. */
    static Map<Identifier, Set<Holder<Structure>>> in(ServerLevel level) {
        Set<Holder<Structure>> generated = new HashSet<>();
        Set<Holder<Biome>> biomes = level.getChunkSource().getGenerator().getBiomeSource().possibleBiomes();
        for (Holder<StructureSet> set : state(level).possibleStructureSets()) {
            for (StructureSet.StructureSelectionEntry entry : set.value().structures()) {
                if (entry.structure().value().biomes().stream().anyMatch(biomes::contains)) {
                    generated.add(entry.structure());
                }
            }
        }
        Registry<WorldStructure> places = level.registryAccess().lookupOrThrow(WorldRegistries.WORLD_STRUCTURE);
        Registry<Structure> structures = level.registryAccess().lookupOrThrow(Registries.STRUCTURE);
        Map<Identifier, Set<Holder<Structure>>> found = new LinkedHashMap<>();
        places.registryKeySet().stream().sorted().forEach(key -> {
            Set<Holder<Structure>> here = new HashSet<>();
            for (Holder<Structure> structure : structures.getTagOrEmpty(WorldStructure.structures(key))) {
                if (generated.contains(structure)) {
                    here.add(structure);
                }
            }
            if (!here.isEmpty()) {
                found.put(key.identifier(), here);
            }
        });
        return found;
    }

    /** What {@code goal} stands for in {@code level}: the places it can hold, or nothing. */
    static Map<Holder<Structure>, Identifier> of(ServerLevel level, CompassGoal goal) {
        Registry<WorldStructure> places = level.registryAccess().lookupOrThrow(WorldRegistries.WORLD_STRUCTURE);
        Map<Holder<Structure>, Identifier> wanted = new HashMap<>();
        in(level).forEach((id, structures) -> {
            WorldStructure place = places.getValue(id);
            if (goal.wholeGroup() ? place != null && place.group().equals(goal.id()) : id.equals(goal.id())) {
                structures.forEach(structure -> wanted.put(structure, id));
            }
        });
        return wanted;
    }

    /** The chunks the structures {@code wanted} may start in, nearest to {@code middle} first. */
    static NearestScan<Wanted> scan(ServerLevel level, Map<Holder<Structure>, Identifier> wanted, ChunkPos middle,
            int radius) {
        ChunkGeneratorStructureState state = state(level);
        state.ensureStructuresGenerated();
        List<NearestScan.Tagged<Wanted>> sources = new ArrayList<>();
        for (Holder<StructureSet> set : state.possibleStructureSets()) {
            Map<Holder<Structure>, Identifier> places = new LinkedHashMap<>();
            for (StructureSet.StructureSelectionEntry entry : set.value().structures()) {
                Identifier place = wanted.get(entry.structure());
                if (place != null) {
                    places.put(entry.structure(), place);
                }
            }
            if (!places.isEmpty()) {
                StructurePlacement placement = set.value().placement();
                sources.add(new NearestScan.Tagged<>(new Wanted(placement, places), source(state, placement, middle)));
            }
        }
        return new NearestScan<>(middle.x(), middle.z(), radius, sources);
    }

    /**
     * Where {@code placement} may start a structure. A random spread, which nearly every set uses, tries one chunk per
     * cell of its grid, and concentric rings have their list of chunks. A placement type of a mod that is neither
     * (Structure Gel's grid, which all of Dungeons Enhanced uses and vanilla's {@code /locate} never finds) is asked for
     * every chunk.
     */
    private static NearestScan.Source source(ChunkGeneratorStructureState state, StructurePlacement placement,
            ChunkPos middle) {
        if (placement instanceof ConcentricRingsStructurePlacement rings) {
            List<ChunkPos> chunks = state.getRingPositionsFor(rings);
            return new NearestScan.Source() {
                @Override
                public int distance(int ring) {
                    return ring == 0 ? 0 : -1;
                }

                @Override
                public void open(int ring, NearestScan.Chunks found) {
                    if (chunks != null) {
                        chunks.stream().filter(chunk -> placement.isStructureChunk(state, chunk.x(), chunk.z()))
                                .forEach(chunk -> found.add(chunk.x(), chunk.z()));
                    }
                }
            };
        }
        GridSource.Test test = (x, z) -> placement.isStructureChunk(state, x, z);
        if (placement instanceof RandomSpreadStructurePlacement spread) {
            return new GridSource(middle.x(), middle.z(), spread.spacing(),
                    (x, z) -> spread.getPotentialStructureChunk(state.getLevelSeed(), x, z), test);
        }
        return GridSource.everyChunk(middle.x(), middle.z(), test);
    }

    private static ChunkGeneratorStructureState state(ServerLevel level) {
        return level.getChunkSource().getGeneratorState();
    }
}
