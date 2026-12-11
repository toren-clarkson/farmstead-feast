package io.farmsteadfeast;

import com.google.gson.*;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.event.server.ServerResourcesReloadedEvent;
import net.minecraft.core.component.DataComponents;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.TagParser;
import org.bukkit.*;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.inventory.FurnaceStartSmeltEvent;
import org.bukkit.event.server.ServerLoadEvent;
import org.bukkit.event.player.PlayerAdvancementDoneEvent;
import org.bukkit.event.player.PlayerRecipeDiscoverEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.entity.Player;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Native ingredient matching only. Datapack identities and CNK mechanics stay authoritative. */
public final class FarmsteadFeast extends JavaPlugin implements Listener {
    private record ItemSpec(String id, Material material, String model, CompoundTag selector, ItemStack stack) {}
    private final Map<String,ItemSpec> items = new LinkedHashMap<>();
    private final Map<NamespacedKey,Integer> cookTimes = new HashMap<>();
    private final Set<NamespacedKey> registered = new HashSet<>();
    private JsonArray recipes;
    private CampOvens ovens;
    private CampOvens fermentingJars;
    private CropVisuals cropVisuals;
    void hidePlant(org.bukkit.entity.ItemDisplay display){if(cropVisuals!=null)cropVisuals.track(display);}
    private PanFeedback panFeedback;
    private Nourishment nourishment;
    private Feasts feasts;
    private Cabinets cabinets;
    private Crates crates;
    private Soils soils;
    private Colonies colonies;
    private WildPlants wildPlants;
    private WildGeneration wildGeneration;
    private VillageGeneration villages;
    private Mats mats;
    private Baskets baskets;
    private CanvasSigns canvasSigns;
    private Ropes ropes;
    private Tomatoes tomatoes;
    private CuttingBoards cuttingBoards;
    private ComparatorSources comparators;
    private Farmers farmers;
    boolean farmerFertilizing(org.bukkit.block.Block block){return farmers!=null&&farmers.fertilizing(block);}
    ComparatorSources comparatorSources(){return comparators;}
    private RecipeBookVisuals recipeBookVisuals;
    private EntityPicks entityPicks;
    private AnimalFoods animalFoods;
    private final Map<NamespacedKey,NamespacedKey> advancementRecipes=new HashMap<>();
    private final Map<NamespacedKey,List<String>> discoveryCriteria=new HashMap<>();

    @Override public void onEnable() {
        ShutdownTrace.start(this);
        try (var input = Objects.requireNonNull(getResource("recipes.json"));
             var reader = new InputStreamReader(input,StandardCharsets.UTF_8)) {
            JsonObject manifest = JsonParser.parseReader(reader).getAsJsonObject();
            recipes = manifest.getAsJsonArray("recipes");
            for(var value:recipes){
                var row=value.getAsJsonObject();
                if(row.has("special_always_known"))continue;
                var recipe=NamespacedKey.fromString(row.get("recipe").getAsString());
                var advancement=new NamespacedKey("farmstead_feast","recipes/"+recipe.getKey());
                advancementRecipes.put(advancement,recipe);
                List<String> criteria=new ArrayList<>();
                for(var c:row.getAsJsonObject("discovery").getAsJsonObject("criteria").entrySet())if(c.getValue().getAsJsonObject().get("trigger").getAsString().equals("minecraft:recipe_unlocked"))criteria.add(c.getKey());
                discoveryCriteria.put(recipe,criteria);
            }
            for (var entry : manifest.getAsJsonObject("items").entrySet()) {
                var value = entry.getValue().getAsJsonObject();
                ItemStack stack = makeStack(value.getAsJsonObject("stack"));
                String model = value.has("model")&&!value.get("model").isJsonNull()?value.get("model").getAsString():null;
                CompoundTag selector = TagParser.parseCompoundFully(value.get("selector").toString());
                items.put(entry.getKey(),new ItemSpec(entry.getKey(),stack.getType(),model,selector,stack));
            }
            getServer().getPluginManager().registerEvents(this,this);
            comparators=new ComparatorSources();getServer().getPluginManager().registerEvents(comparators,this);
            nourishment=new Nourishment(this);nourishment.start(this);
            var vanillaFoods=new VanillaFoods(this);getServer().getPluginManager().registerEvents(vanillaFoods,this);vanillaFoods.start();
            getServer().getPluginManager().registerEvents(new ConsumerEffects(this,nourishment,manifest.getAsJsonObject("consumers"),manifest.getAsJsonArray("horse_feed_users")),this);
            getServer().getPluginManager().registerEvents(new BookInteractions(),this);
            getServer().getPluginManager().registerEvents(new PanPlacement(),this);
            getServer().getPluginManager().registerEvents(new KnifeSmithing(this),this);
            getServer().getPluginManager().registerEvents(new Backstabbing(),this);
            getServer().getPluginManager().registerEvents(new KnifeInteractions(this),this);
            getServer().getPluginManager().registerEvents(new TomatoProjectiles(),this);
            cuttingBoards=new CuttingBoards();getServer().getPluginManager().registerEvents(cuttingBoards,this);cuttingBoards.start(this);
            getServer().getPluginManager().registerEvents(new TradeIngredients(this),this);
            getServer().getPluginManager().registerEvents(new PlacedMilestones(manifest.getAsJsonArray("placements")),this);
            animalFoods=new AnimalFoods(this,manifest.getAsJsonObject("animal_food"));getServer().getPluginManager().registerEvents(animalFoods,this);animalFoods.start();
            panFeedback=new PanFeedback();panFeedback.start(this);
            ovens=new CampOvens(this,manifest.getAsJsonArray("camp_oven"));
            getServer().getPluginManager().registerEvents(ovens,this);
            ovens.start();
            cropVisuals=new CropVisuals(this);
            getServer().getPluginManager().registerEvents(cropVisuals,this);
            cropVisuals.start();
            feasts=new Feasts(this,nourishment,manifest.getAsJsonArray("feasts"));getServer().getPluginManager().registerEvents(feasts,this);feasts.start();
            fermentingJars=new CampOvens(this,manifest.getAsJsonArray("fermenting_jar"),true);getServer().getPluginManager().registerEvents(fermentingJars,this);fermentingJars.start();
            cabinets=new Cabinets(this,manifest.getAsJsonArray("cabinets"));getServer().getPluginManager().registerEvents(cabinets,this);cabinets.start();
            crates=new Crates(this,manifest.getAsJsonArray("crates"),manifest.getAsJsonObject("tatami"),manifest.getAsJsonObject("rice_bale"));getServer().getPluginManager().registerEvents(crates,this);crates.start();
            ropes=new Ropes(this,crates,manifest.getAsJsonObject("ropes"));getServer().getPluginManager().registerEvents(ropes,this);ropes.start();
            tomatoes=new Tomatoes(this,crates,ropes);getServer().getPluginManager().registerEvents(tomatoes,this);tomatoes.start();
            canvasSigns=new CanvasSigns(this,manifest.getAsJsonObject("canvas_signs"));getServer().getPluginManager().registerEvents(canvasSigns,this);canvasSigns.start();
            baskets=new Baskets(this,crates,manifest.getAsJsonObject("baskets"));getServer().getPluginManager().registerEvents(baskets,this);baskets.start();
            mats=new Mats(this,crates,manifest.getAsJsonObject("mats"));getServer().getPluginManager().registerEvents(mats,this);mats.start();
            colonies=new Colonies(this,crates,manifest.getAsJsonObject("colonies"));getServer().getPluginManager().registerEvents(colonies,this);
            wildPlants=new WildPlants(this,crates,manifest.getAsJsonObject("wild_plants"));getServer().getPluginManager().registerEvents(wildPlants,this);wildPlants.start();
            soils=new Soils(this,crates,colonies,wildPlants,tomatoes,manifest.getAsJsonObject("soils"));getServer().getPluginManager().registerEvents(soils,this);soils.start();
            farmers=new Farmers(this,soils);getServer().getPluginManager().registerEvents(farmers,this);farmers.start();
            wildGeneration=new WildGeneration(this,crates,manifest.getAsJsonObject("wild_plants"),manifest.getAsJsonObject("colonies"));getServer().getPluginManager().registerEvents(wildGeneration,this);wildGeneration.start();
            villages=new VillageGeneration(this,crates,colonies,manifest.getAsJsonObject("villages"));getServer().getPluginManager().registerEvents(villages,this);villages.start();
            recipeBookVisuals=new RecipeBookVisuals(this);getServer().getPluginManager().registerEvents(recipeBookVisuals,this);recipeBookVisuals.start();
            entityPicks=new EntityPicks(this);getServer().getPluginManager().registerEvents(entityPicks,this);entityPicks.start();
            comparators.start(this);
            getServer().getPluginManager().registerEvents(new BlockSounds(this),this);
        } catch (Exception error) {
            getLogger().log(java.util.logging.Level.SEVERE,"Unable to load Farmstead Feast recipe definitions",error);
            getServer().getPluginManager().disablePlugin(this);
        }
    }

    @Override public void onDisable() {
        if(tomatoes!=null)tomatoes.close();
        if(farmers!=null)farmers.close();
        if(cuttingBoards!=null)cuttingBoards.close();
        if(canvasSigns!=null)canvasSigns.close();
        if(villages!=null)villages.close();
        if(animalFoods!=null)animalFoods.close();
        if(ovens!=null)ovens.close();
        if(cropVisuals!=null)cropVisuals.close();
        if(panFeedback!=null)panFeedback.close();
        if(nourishment!=null)nourishment.close();
        if(feasts!=null)feasts.close();
        if(cabinets!=null)cabinets.close();
        if(fermentingJars!=null)fermentingJars.close();
        if(soils!=null)soils.close();
        if(wildGeneration!=null)wildGeneration.close();
        if(crates!=null)crates.close();
        if(recipeBookVisuals!=null)recipeBookVisuals.close();
        if(entityPicks!=null)entityPicks.close();
        if(comparators!=null)comparators.close();
        RecipeRegistration.run(()->RecipeRegistration.removeAll(registered));
        registered.clear();cookTimes.clear();
    }

    @EventHandler public void serverLoaded(ServerLoadEvent event) { refresh(); }
    @EventHandler public void resourcesReloaded(ServerResourcesReloadedEvent event){getServer().getScheduler().runTask(this,this::refresh);}
    private void refresh(){try{registerRecipes();}catch(RuntimeException|LinkageError error){getLogger().log(java.util.logging.Level.SEVERE,"Unable to register Farmstead Feast native recipes",error);getServer().getPluginManager().disablePlugin(this);}}
    boolean isItem(ItemStack stack,String id){
        if(stack==null||stack.isEmpty())return false;
        if(id.equals("minecraft:water"))return isItem(stack,"minecraft:water_bucket")||
            (stack.getItemMeta() instanceof org.bukkit.inventory.meta.PotionMeta p&&p.getBasePotionType()==org.bukkit.potion.PotionType.WATER)||pailLiquid(stack,"water");
        if(id.equals("cnk:milk_bottle")&&pailLiquid(stack,"milk"))return true;
        ItemSpec spec=items.get(id);return spec!=null&&matches(stack,spec);
    }
    boolean pailLiquid(ItemStack s,String liquid){
        var data=CraftItemStack.asNMSCopy(s).get(DataComponents.CUSTOM_DATA);
        if(data==null)return false;
        var pail=data.copyTag().getCompoundOrEmpty("cnk").getCompoundOrEmpty("pail");
        return liquid.equals(pail.getStringOr("liquid",""))&&pail.getIntOr("quantity",0)>0;
    }
    String identity(ItemStack s){
        if(s==null||s.isEmpty())return "minecraft:air";
        var data=CraftItemStack.asNMSCopy(s).get(DataComponents.CUSTOM_DATA);
        if(data!=null){var tag=data.copyTag();var own=tag.getCompoundOrEmpty("farmstead_feast");
            if(own.contains("id"))return "farmstead_feast:"+own.getStringOr("id","");
            var cnk=tag.getCompoundOrEmpty("cnk");var ingredient=cnk.getCompoundOrEmpty("ingredient");
            if(ingredient.contains("type"))return "cnk:"+ingredient.getStringOr("type","");
            var pail=cnk.getCompoundOrEmpty("pail");if(pail.contains("liquid"))return "cnk:pail/"+pail.getStringOr("liquid","");
        }
        return s.getType().getKey().toString();
    }
    ItemStack item(String id){return Objects.requireNonNull(items.get(id),id).stack().clone();}
    @EventHandler public void advancementDone(PlayerAdvancementDoneEvent event){var key=advancementRecipes.get(event.getAdvancement().getKey());if(key!=null)event.getPlayer().discoverRecipe(key);}
    @EventHandler public void joined(PlayerJoinEvent event){restoreKnown(event.getPlayer());}
    private void restoreKnown(Player player){
        for(var value:recipes){var row=value.getAsJsonObject();if(row.has("special_always_known"))player.discoverRecipe(NamespacedKey.fromString(row.get("recipe").getAsString()));}
        for(var entry:advancementRecipes.entrySet()){var a=Bukkit.getAdvancement(entry.getKey());if(a!=null&&player.getAdvancementProgress(a).isDone())player.discoverRecipe(entry.getValue());}
    }
    @EventHandler(priority=EventPriority.MONITOR,ignoreCancelled=true) public void recipeDiscovered(PlayerRecipeDiscoverEvent event){
        if(!discoveryCriteria.containsKey(event.getRecipe()))return;
        // Defer until the native discovery operation commits; avoid recursion.
        getServer().getScheduler().runTask(this,()->{
            if(!event.getPlayer().isOnline()||!event.getPlayer().hasDiscoveredRecipe(event.getRecipe()))return;
            for(var entry:advancementRecipes.entrySet())if(entry.getValue().equals(event.getRecipe())){
                var advancement=Bukkit.getAdvancement(entry.getKey());if(advancement==null)return;
                var progress=event.getPlayer().getAdvancementProgress(advancement);
                for(String criterion:discoveryCriteria.get(event.getRecipe()))progress.awardCriteria(criterion);
            }
        });
    }

    ItemStack makeStack(JsonObject definition) {
        // Manifest data is JSON, not command SNBT. Converting JSON numbers to
        // untyped SNBT broke valid values beyond the signed-int range.
        var registry=((org.bukkit.craftbukkit.CraftServer)Bukkit.getServer()).getServer().registryAccess();
        var parsed=net.minecraft.world.item.ItemStack.CODEC.parse(
            registry.createSerializationContext(com.mojang.serialization.JsonOps.INSTANCE),definition);
        var stack=parsed.getOrThrow(message->new IllegalArgumentException("Invalid manifest item "+definition.get("id")+": "+message));
        return CraftItemStack.asBukkitCopy(stack);
    }

    private boolean matches(ItemStack stack,ItemSpec wanted) {
        if (stack==null || stack.isEmpty() || stack.getType()!=wanted.material()) return false;
        var actualModel=stack.getData(DataComponentTypes.ITEM_MODEL);
        String model=actualModel==null?null:actualModel.asString();
        if(wanted.id().startsWith("minecraft:")) {
            // A canonical custom item cannot masquerade as its vanilla carrier.
            for(ItemSpec custom:items.values()) {
                if(!custom.id().startsWith("minecraft:") && custom.material()==stack.getType() && Objects.equals(custom.model(),model)) return false;
            }
            return true;
        }
        if(!Objects.equals(wanted.model(),model))return false;
        var data=CraftItemStack.asNMSCopy(stack).get(DataComponents.CUSTOM_DATA);
        return data!=null && NbtUtils.compareNbt(wanted.selector(),data.copyTag(),true);
    }

    private RecipeChoice choice(JsonArray alternatives) {
        List<ItemSpec> options=new ArrayList<>();
        for(var id:alternatives)options.add(Objects.requireNonNull(items.get(id.getAsString()),id.getAsString()));
        options.sort(java.util.Comparator.comparingInt(spec->{var model=spec.stack().getData(io.papermc.paper.datacomponent.DataComponentTypes.ITEM_MODEL);return model!=null&&(model.asString().equals("farmstead_feast:canvas_sign")||model.asString().equals("farmstead_feast:hanging_canvas_sign"))?0:1;}));
        if(options.isEmpty())throw new IllegalArgumentException("Empty source ingredient group");
        return RecipeChoice.predicateChoice(stack -> options.stream().anyMatch(spec -> matches(stack,spec)),options.getFirst().stack().clone());
    }

    private void registerRecipes() {
        if(!isEnabled()||recipes==null)return;
        var additions=new ArrayList<Recipe>();
        var remainders=new LinkedHashMap<NamespacedKey,Boolean>();
        cookTimes.clear();
        for(var value:recipes) {
            var row=value.getAsJsonObject();
            NamespacedKey key=Objects.requireNonNull(NamespacedKey.fromString(row.get("recipe").getAsString()));
            ItemStack output=row.has("stack")?makeStack(row.getAsJsonObject("stack")):items.get(row.get("canonical_output").getAsString()).stack().clone();
            output.setAmount(row.get("quantity").getAsInt());
            String type=row.get("type").getAsString();
            Recipe recipe;
            if(type.equals("minecraft:crafting_shaped")) {
                ShapedRecipe shaped=new ShapedRecipe(key,output);
                List<String> pattern=new ArrayList<>();for(var line:row.getAsJsonArray("pattern"))pattern.add(line.getAsString());
                shaped.shape(pattern.toArray(String[]::new));
                for(var ingredient:row.getAsJsonObject("keys").entrySet())shaped.setIngredient(ingredient.getKey().charAt(0),choice(ingredient.getValue().getAsJsonArray()));
                recipe=shaped;
            } else if(type.equals("minecraft:crafting_shapeless")) {
                ShapelessRecipe shapeless=new ShapelessRecipe(key,output);
                for(var group:row.getAsJsonArray("ingredient_groups"))shapeless.addIngredient(choice(group.getAsJsonArray()));
                recipe=shapeless;
            } else {
                int ticks=row.get("cooking_ticks").getAsInt();
                float xp=row.get("experience").getAsFloat();
                RecipeChoice input=choice(row.getAsJsonArray("ingredient_groups").get(0).getAsJsonArray());
                recipe=switch(type) {
                    case "minecraft:smelting" -> new FurnaceRecipe(key,output,input,xp,ticks);
                    case "minecraft:smoking" -> new SmokingRecipe(key,output,input,xp,ticks*2);
                    case "minecraft:blasting" -> new BlastingRecipe(key,output,input,xp,ticks*2);
                    case "minecraft:campfire_cooking" -> new CampfireRecipe(key,output,input,xp,ticks);
                    default -> throw new IllegalArgumentException("Unsupported native recipe: "+type);
                };
                cookTimes.put(key,ticks);
            }
            String group=row.has("group")?row.get("group").getAsString():"farmstead_feast:"+row.get("canonical_output").getAsString().replace(':','/');
            if(recipe instanceof ShapedRecipe r)r.setGroup(group);
            if(recipe instanceof ShapelessRecipe r)r.setGroup(group);
            if(recipe instanceof CookingRecipe<?> r)r.setGroup(group);
            additions.add(recipe);
            remainders.put(key,row.has("keep_water")&&row.get("keep_water").getAsBoolean());
        }
        var previous=new LinkedHashSet<>(registered);
        try{RecipeRegistration.run(()->{
            RecipeRegistration.removeAll(registered);registered.clear();
            RecipeRegistration.addAll(additions);
            for(var entry:remainders.entrySet()){
                if(Bukkit.getRecipe(entry.getKey())==null)throw new IllegalStateException("Recipe registration failed: "+entry.getKey());
                registered.add(entry.getKey());CraftingRemainders.install(entry.getKey(),entry.getValue());
            }
            registered.add(FoodServing.install(this));
        });}catch(RuntimeException|Error error){registered.clear();registered.addAll(previous);throw error;}
        if(recipeBookVisuals!=null)recipeBookVisuals.rebuild(registered);
        for(Player player:Bukkit.getOnlinePlayers())restoreKnown(player);
        getLogger().info("Registered "+registered.size()+" Farmstead Feast native recipes");
    }

    @EventHandler(ignoreCancelled=true) public void cookingStarts(FurnaceStartSmeltEvent event) {
        Integer ticks=cookTimes.get(event.getRecipe().getKey());
        if(ticks!=null)event.setTotalCookTime(ticks);
    }
}
