package justfatlard.knick_knacks;

import justfatlard.knick_knacks.integration.KragleGlue;
import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.metadata.version.VersionPredicate;
import net.minecraft.ChatFormatting;
import net.minecraft.core.BlockPos;
import net.minecraft.commands.Commands;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.Identifier;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Interaction;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.phys.Vec3;

import java.util.UUID;

import net.minecraft.commands.CommandPermissionLevels;
/**
 * Kragle on a knack: the same bottle of glue, the same rules, on a thing set down rather than a
 * block. Right-click a knack with it and nobody else picks it up, eats it, turns it, piles on it or
 * shoots it, and it stays put when what it rests on goes. Sneak and use it again to take it off.
 * The one who glued it and operators can do anything with it, as with a glued block.
 *
 * <p>A knack is glued with what it rests on, too, and with a glued area it sits in: a loaf on a glued
 * table is as much its owners' as the table, and nobody else sets a thing down on glue or in a glued
 * area, as nobody else builds there. That glue is Kragle's own, asked of it through
 * {@link KragleGlue} where Kragle 1.2.0 or later is installed, and it comes off with the block's.
 *
 * <p>The bottle is found by its name rather than compiled against Kragle, and everything is said in
 * Kragle's own words, so a glued knack and a glued block say the same thing. A bottle's glue is two
 * tags on the interaction: who, and what they were called.
 */
public final class Glue {
	private Glue() {}

	private static final Identifier KRAGLE = Identifier.fromNamespaceAndPath("kragle", "kragle");
	/**
	 * Kragle's own sound for its glue holding fast, which Kragle composes for a Pandorical client,
	 * so a glued knack sounds as a glued block does; by name, as the bottle is. A Kragle older than
	 * the sound leaves the refusal silent, where it used to borrow a shulker box shutting.
	 */
	private static final SoundEvent KRAGLE_HELD = SoundEvent.createVariableRangeEvent(Identifier.fromNamespaceAndPath("kragle", "held"));
	private static final String OWNER_TAG = "knick_knacks_kragled_";
	private static final String NAME_TAG = "knick_knacks_kragled_by_";

	/** Whether Kragle can be asked about the glue on a place: installed, and new enough to answer. */
	private static final boolean KRAGLE_PLACES = FabricLoader.getInstance().getModContainer("kragle").map(kragle -> {
		try {
			return VersionPredicate.parse(">=1.2.0").test(kragle.getMetadata().getVersion());
		} catch (Exception unreadable) {
			return false;
		}
	}).orElse(false);

	static boolean isKragle(ItemStack stack) {
		return !stack.isEmpty() && BuiltInRegistries.ITEM.getKey(stack.getItem()).equals(KRAGLE);
	}

	public static boolean isGlued(Interaction handle) {
		return owner(handle) != null || placeGlue(handle) != null;
	}

	/** Who glued it, for the card; null if nobody did. */
	public static String gluedBy(Interaction handle) {
		for (String tag : handle.entityTags()) {
			if (tag.startsWith(NAME_TAG)) return tag.substring(NAME_TAG.length());
		}
		if (owner(handle) != null) return "somebody";
		return placeGlue(handle);
	}

	/** Whose glue holds the block it rests on or the area it sits in; null for nobody's, or without Kragle to ask. */
	private static String placeGlue(Interaction handle) {
		if (!KRAGLE_PLACES || !(handle.level() instanceof ServerLevel level)) return null;
		return KragleGlue.gluedBy(level, Knack.restsOn(handle), Knack.space(handle));
	}

	/** Whether glue keeps this player from setting a thing down against this block or in this space; says why when it does. */
	static boolean refusesSettingDown(ServerPlayer player, ServerLevel level, BlockPos restsOn, BlockPos space) {
		if (!KRAGLE_PLACES || KragleGlue.mayTouch(player, restsOn, space)) return false;
		player.sendSystemMessage(Component.translatable("kragle.no_building", KragleGlue.gluedBy(level, restsOn, space)).withStyle(ChatFormatting.RED), true);
		return true;
	}

	/** Whether this player may take, eat, turn, pile on or unglue it; says why not when they may not. */
	static boolean allows(ServerPlayer player, Interaction handle) {
		if (mayTouch(player, handle)) return true;
		player.sendSystemMessage(Component.translatable("kragle.refused", gluedBy(handle)).withStyle(ChatFormatting.RED), true);
		player.level().playSound(null, handle.getX(), handle.getY(), handle.getZ(), KRAGLE_HELD, SoundSource.BLOCKS, 1.0F, 1.0F);
		return false;
	}

	static boolean mayTouch(ServerPlayer player, Interaction handle) {
		UUID owner = owner(handle);
		if (owner != null && !owner.equals(player.getUUID()) && !isOperator(player)) return false;
		return !KRAGLE_PLACES || KragleGlue.mayTouch(player, Knack.restsOn(handle), Knack.space(handle));
	}

	/** The bottle used on a knack: glue it, or with a sneak take the glue off. */
	static boolean use(ServerPlayer player, ServerLevel level, Knack.Pile pile, ItemStack bottle) {
		Interaction handle = pile.handle();
		UUID owner = owner(handle);
		Vec3 at = handle.position();

		if (owner == null && placeGlue(handle) != null) {
			// Glued with the block it rests on or the area it is in: that glue is the block's to give up.
			player.sendSystemMessage(Component.translatableWithFallback("knick_knacks.glued_with_place",
				"Glued with what it rests on, by %s: the glue comes off with that", placeGlue(handle)).withStyle(ChatFormatting.GRAY), true);
			return true;
		}

		if (player.isSecondaryUseActive()) {
			if (owner == null) return false;
			if (!mayTouch(player, handle)) {
				player.sendSystemMessage(Component.translatable("kragle.not_yours", gluedBy(handle)).withStyle(ChatFormatting.RED), true);
				return true;
			}
			handle.entityTags().removeIf(tag -> tag.startsWith(OWNER_TAG));
			Knack.refresh(level, handle);
			level.playSound(null, at.x, at.y, at.z, SoundEvents.HONEY_BLOCK.breakSound().orElseThrow().value(), SoundSource.BLOCKS, 0.8F, 1.0F);
			player.sendSystemMessage(Component.translatable("kragle.unglued").withStyle(ChatFormatting.GRAY), true);
			return true;
		}

		if (owner != null) {
			player.sendSystemMessage(Component.translatable(owner.equals(player.getUUID()) ? "kragle.already_yours" : "kragle.already_theirs",
				gluedBy(handle)).withStyle(ChatFormatting.GRAY), true);
			return true;
		}

		handle.addTag(OWNER_TAG + player.getUUID());
		handle.addTag(NAME_TAG + player.getName().getString());
		if (!player.getAbilities().instabuild) bottle.shrink(1);
		Knack.refresh(level, handle);
		level.playSound(null, at.x, at.y, at.z, SoundEvents.HONEY_BLOCK.placeSound().orElseThrow().value(), SoundSource.BLOCKS, 0.8F, 1.4F);
		Vec3 middle = Knack.anchorOf(handle);
		level.sendParticles(ParticleTypes.WHITE_SMOKE, middle.x, middle.y + 0.1, middle.z, 6, 0.15, 0.1, 0.15, 0.01);
		player.sendSystemMessage(Component.translatable("kragle.glued", pile.topItem().getHoverName()).withStyle(ChatFormatting.WHITE), true);
		return true;
	}

	private static UUID owner(Interaction handle) {
		for (String tag : handle.entityTags()) {
			if (!tag.startsWith(OWNER_TAG) || tag.startsWith(NAME_TAG)) continue;
			try {
				return UUID.fromString(tag.substring(OWNER_TAG.length()));
			} catch (IllegalArgumentException ignored) {
				// Not ours after all.
			}
		}
		return null;
	}

	/** Operators can unglue anything, as with a glued block: the only way back from a player who left. */
	private static boolean isOperator(ServerPlayer player) {
		return CommandPermissionLevels.LEVEL_GAMEMASTERS.check(player.createCommandSourceStack().permissions());
	}
}
