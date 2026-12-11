package io.farmsteadfeast.tests;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.minecraft.server.*;
import net.minecraft.server.level.ServerPlayer;
import org.bukkit.*;
import org.bukkit.event.*;
import org.bukkit.event.server.ServerLoadEvent;
import org.bukkit.plugin.java.JavaPlugin;

/** Real native advancement files and an online player, isolated from user worlds. */
public final class ReloadChecks extends JavaPlugin implements Listener {
    static final Set<String> TRANSIENT=Set.of("cnk:cooldown","cnk:gift_box","cnk:pail","cnk:parcel","cnk:scythe","cnk:seed","cnk:sprite_use","cnk:sweet_berry_scythe","cnk:wine/get_time","farmstead_feast:branding/refresh","farmstead_feast:composting/refresh","farmstead_feast:migrate/legacy_egg");
    int checks;boolean finished,pending;ServerPlayer player;ObservedAdvancements observed;
    Map<String,Set<String>> progress;Set<Object> known;Map<String,String> recipes;
    net.minecraft.nbt.CompoundTag discovery,pageLookup;String bookKey;
    long reloadStart;final JsonObject observations=new JsonObject();
    static final class ObservedAdvancements extends PlayerAdvancements {
        int reloads;int stopAfter=3;
        ObservedAdvancements(MinecraftServer server,Path file,ServerPlayer player){super(net.minecraft.util.datafix.DataFixers.getDataFixer(),server.getPlayerList(),server.getAdvancements(),file,player);}
        @Override public void reload(ServerAdvancementManager manager){if(++reloads>stopAfter)throw new AssertionError("Repeated full advancement reload: "+reloads);super.reload(manager);}
    }
    void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    void guarded(Runnable action){try{action.run();}catch(Throwable error){getLogger().log(java.util.logging.Level.SEVERE,"FF_PAPER_FAIL",error);finish(false);}}
    @Override public void onEnable(){Object resume=System.getProperties().remove("farmstead.reload.probe.resume");if(resume instanceof Runnable continuation){Bukkit.getScheduler().runTaskLater(this,continuation,5);return;}getServer().getPluginManager().registerEvents(this,this);Bukkit.getScheduler().runTaskLater(this,()->guarded(this::start),5);}
    static java.lang.reflect.Field field(Class<?> type,String name){try{var f=type.getDeclaredField(name);f.setAccessible(true);return f;}catch(ReflectiveOperationException e){throw new IllegalStateException(e);}}
    Map<String,Set<String>> progress(){var out=new TreeMap<String,Set<String>>();for(var holder:player.level().getServer().getAdvancements().getAllAdvancements()){if(TRANSIENT.contains(holder.id().toString()))continue;var awarded=new TreeSet<String>();player.getAdvancements().getOrStartProgress(holder).getCompletedCriteria().forEach(awarded::add);if(!awarded.isEmpty())out.put(holder.id().toString(),awarded);}return out;}
    @SuppressWarnings("unchecked") Set<Object> known(){try{return Set.copyOf((Set<Object>)field(net.minecraft.stats.ServerRecipeBook.class,"known").get(player.getRecipeBook()));}catch(ReflectiveOperationException e){throw new IllegalStateException(e);}}
    Map<String,String> recipes(){var out=new TreeMap<String,String>();for(var holder:player.level().getServer().getRecipeManager().getRecipes())out.put(holder.id().identifier().toString(),holder.value().getClass().getName());return out;}
    void retained(){var book=player.level().getServer().getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:cookbook"));check(discovery.equals(book.getCompoundOrEmpty("database").getCompoundOrEmpty(bookKey)),"Cookbook discovery flags survive reload");check(pageLookup.equals(book.getCompoundOrEmpty("page_lookup")),"Every cookbook lookup and page number survives reload");var actual=progress();var lost=new TreeMap<String,Set<String>>();for(var e:progress.entrySet()){var missing=new TreeSet<>(e.getValue());missing.removeAll(actual.getOrDefault(e.getKey(),Set.of()));if(!missing.isEmpty())lost.put(e.getKey(),missing);}observations.add("missing_progress",new Gson().toJsonTree(lost));check(lost.isEmpty(),"Every durable saved advancement criterion survives reload: "+lost);check(known().containsAll(known),"Known recipes survive reload");check(recipes.equals(recipes()),"All native recipes and custom remainder/serving classes survive reload");}
    void refresh(String label){observed.reloads=0;long start=System.nanoTime();Bukkit.getPluginManager().callEvent(new ServerLoadEvent(ServerLoadEvent.LoadType.RELOAD));observations.addProperty(label+"_advancement_reloads",observed.reloads);observations.addProperty(label+"_nanoseconds",System.nanoTime()-start);check(observed.reloads==1,"One full advancement refresh for "+label);check(Bukkit.getPluginManager().isPluginEnabled("FarmsteadFeast"),"Companion remains enabled");retained();}
    void failureAtomicity()throws Exception{
        var plugin=Bukkit.getPluginManager().getPlugin("FarmsteadFeast");var type=plugin.getClass().getClassLoader().loadClass("io.farmsteadfeast.RecipeRegistration");var run=type.getDeclaredMethod("run",Runnable.class);run.setAccessible(true);
        var manager=player.level().getServer().getRecipeManager();var original=manager.recipes;var flags=field(net.minecraft.world.item.crafting.RecipeManager.class,"enabledFlags");var before=flags.get(manager);var key=manager.getRecipes().iterator().next().id();observed.reloads=0;
        try{run.invoke(null,(Runnable)()->{manager.recipes.removeRecipe(key);throw new IllegalStateException("expected rollback");});throw new AssertionError("Batch unexpectedly succeeded");}catch(java.lang.reflect.InvocationTargetException e){check(e.getCause() instanceof IllegalStateException&&e.getCause().getMessage().equals("expected rollback"),"Batch preserves original failure");}
        check(manager.recipes==original&&flags.get(manager)==before,"Failure restores recipe map and feature flags");check(observed.reloads==1,"Failure publishes restored state only once");retained();
    }
    void start(){
        try{
            var server=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer();var profile=new com.mojang.authlib.GameProfile(UUID.randomUUID(),"ReloadProbe");
            player=new ServerPlayer(server,server.overworld(),profile,net.minecraft.server.level.ClientInformation.createDefault());
            var connection=new net.minecraft.network.Connection(net.minecraft.network.protocol.PacketFlow.SERVERBOUND){@Override public void send(net.minecraft.network.protocol.Packet<?> p){} @Override public void send(net.minecraft.network.protocol.Packet<?> p,io.netty.channel.ChannelFutureListener l){} @Override public void send(net.minecraft.network.protocol.Packet<?> p,io.netty.channel.ChannelFutureListener l,boolean flush){}};
            connection.channel=new io.netty.channel.embedded.EmbeddedChannel();connection.channel.pipeline().addLast("packet_handler",new io.netty.channel.ChannelInboundHandlerAdapter());player.connection=new net.minecraft.server.network.ServerGamePacketListenerImpl(server,connection,player,net.minecraft.server.network.CommonListenerCookie.createInitial(profile,false));player.setPos(0,90,0);server.getPlayerList().getPlayers().add(player);server.getPlayerList().getPlayersByUUID().put(player.getUUID(),player);
            Path file=Path.of("reload-progress",profile.id()+".json");Files.createDirectories(file.getParent());observed=new ObservedAdvancements(server,file,player);field(ServerPlayer.class,"advancements").set(player,observed);
            for(var holder:server.getAdvancements().getAllAdvancements()){var value=observed.getOrStartProgress(holder);for(var criterion:holder.value().criteria().keySet())value.grantProgress(criterion);}
            observed.save();progress=progress();check(progress.size()>=5000,"At least 5000 real native advancement progress records");check(Files.size(file)>300000,"Large progress file was written through native save codec");observations.addProperty("advancement_records",progress.size());observations.addProperty("progress_file_bytes",Files.size(file));observations.addProperty("transient_self_revoking_ids",TRANSIENT.size());
            var selected=new ArrayList<NamespacedKey>();for(String ns:List.of("minecraft","farmstead_feast")){int n=0;for(var holder:server.getRecipeManager().getRecipes())if(holder.id().identifier().getNamespace().equals(ns)&&n++<100)selected.add(NamespacedKey.fromString(holder.id().identifier().toString()));}player.getBukkitEntity().discoverRecipes(selected);
            var source=player.createCommandSourceStack().withPermission(server.createCommandSourceStack().permissions());server.getCommands().performPrefixedCommand(source,"function cnk:cookbook/database/set/main {flag:\"item.farmstead_feast.fennel_seeds\"}");bookKey=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:temp")).getCompoundOrEmpty("database").getStringOr("key","");var book=server.getCommandStorage().get(net.minecraft.resources.Identifier.parse("cnk:cookbook"));discovery=book.getCompoundOrEmpty("database").getCompoundOrEmpty(bookKey).copy();pageLookup=book.getCompoundOrEmpty("page_lookup").copy();check(discovery.getBooleanOr("item.farmstead_feast.fennel_seeds",false),"Native cookbook discovery flag is stored before reload");check(pageLookup.size()>362&&pageLookup.contains("farmstead_feast.crop_seeds"),"Full cookbook lookup includes the FSF seed page before reload");observations.addProperty("cookbook_lookup_entries",pageLookup.size());
            known=known();check(known.size()>100,"Online player has real known recipes to preserve");observations.addProperty("known_recipes",known.size());recipes=recipes();check(recipes.values().stream().anyMatch(v->v.contains("CraftingRemainders")),"Native remainder recipes are present");check(recipes.values().stream().anyMatch(v->v.contains("FoodServing")),"Portable-pot special recipe is present");
            refresh("first_registration");refresh("repeat_registration");failureAtomicity();
            observed.reloads=0;reloadStart=System.nanoTime();pending=true;Bukkit.dispatchCommand(Bukkit.getConsoleSender(),"minecraft:reload");
        }catch(Exception error){throw new IllegalStateException(error);}
    }
    @EventHandler public void reloaded(io.papermc.paper.event.server.ServerResourcesReloadedEvent event){if(!pending)return;pending=false;Bukkit.getScheduler().runTaskLater(this,()->guarded(()->{
        observations.addProperty("datapack_reload_advancement_reloads",observed.reloads);observations.addProperty("datapack_reload_nanoseconds",System.nanoTime()-reloadStart);check(observed.reloads==2,"Real datapack reload plus companion registration each refresh once");retained();
        observed.reloads=0;long fullStart=System.nanoTime();
        System.getProperties().put("farmstead.reload.probe.resume",(Runnable)()->guarded(()->{
            observations.addProperty("bukkit_reload_advancement_reloads",observed.reloads);observations.addProperty("bukkit_reload_nanoseconds",System.nanoTime()-fullStart);
            check(observed.reloads>=2&&observed.reloads<=4,"Actual Bukkit reload has bounded vanilla/disable/registration refreshes");check(Bukkit.getPluginManager().isPluginEnabled("FarmsteadFeast"),"Fresh companion classloader enables after actual reload");
            var channel=(io.netty.channel.embedded.EmbeddedChannel)player.connection.connection.channel;channel.runPendingTasks();var loader=Bukkit.getPluginManager().getPlugin("FarmsteadFeast").getClass().getClassLoader();
            for(String handler:List.of("farmstead_feast_recipe_book","farmstead_feast_entity_picks")){var installed=channel.pipeline().get(handler);check(installed!=null&&installed.getClass().getClassLoader()==loader,"Fresh companion packet listener survives actual reload: "+handler);}
            retained();finish(true);
        }));
        Bukkit.reload();
    }),3);}
    void finish(boolean passed){if(finished)return;finished=true;try{
        if(observed!=null)observed.stopAfter=Integer.MAX_VALUE;
        var result=new JsonObject();result.addProperty("status",passed?"passed":"failed");result.addProperty("checks",checks);result.add("reload_observations",observations);result.add("validated_source_recipes",new JsonArray());result.add("validated_features",new JsonArray());Files.writeString(Path.of("paper-tests.json"),new GsonBuilder().setPrettyPrinting().create().toJson(result));
        getLogger().info("FF_PAPER_COMPLETE "+(passed?"passed":"failed")+" "+checks);
        if(player!=null){var server=player.level().getServer();server.getPlayerList().getPlayers().remove(player);server.getPlayerList().getPlayersByUUID().remove(player.getUUID());player.discard();}
    }catch(Exception e){throw new IllegalStateException(e);}finally{Bukkit.shutdown();}}
}
