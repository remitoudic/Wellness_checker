import {registry} from "@web/core/registry";

/**
 * Opens the daily check-in once the web client is ready, if the user has not
 * answered yet today.
 */
export const wellnessCheckService = {
    dependencies: ["action", "orm"],
    start(env, {action, orm}) {
        const prompt = async () => {
            try {
                if (await orm.silent.call("res.users", "check_wellness_prompt", [])) {
                    await action.doAction(
                        "hr_wellness_check.action_hr_wellness_check_wizard"
                    );
                }
            } catch (error) {
                // The check-in is optional: it must never block the web client.
                console.warn("Wellness Check: the prompt could not be opened", error);
            }
        };
        env.bus.addEventListener("WEB_CLIENT_READY", prompt, {once: true});
    },
};

registry.category("services").add("hr_wellness_check", wellnessCheckService);
