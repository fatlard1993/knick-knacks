package justfatlard.knick_knacks.integration;

import java.util.List;
import justfatlard.kragle.api.KragleApi;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;

/**
 * Kragle's own glue on the places a knack is: the block it rests on, and the space it sits in, which
 * a glued area covers. Compiled against Kragle and only loaded where it is installed.
 */
public final class KragleGlue {
	private KragleGlue() {}

	/** Whose glue holds a knack at these places, as Kragle names them; null if nobody's does. */
	public static String gluedBy(ServerLevel level, BlockPos restsOn, BlockPos space) {
		List<KragleApi.Owner> owners = KragleApi.gluedBy(level, restsOn);
		if (owners.isEmpty()) owners = KragleApi.gluedBy(level, space);
		return owners.isEmpty() ? null : KragleApi.names(owners);
	}

	public static boolean mayTouch(ServerPlayer player, BlockPos restsOn, BlockPos space) {
		return KragleApi.mayTouch(player, restsOn) && KragleApi.mayTouch(player, space);
	}
}
