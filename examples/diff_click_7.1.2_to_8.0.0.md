# API diff: click 7.1.2 → 8.0.0

- SemVer: actual bump = `major`, expected = `major`, verdict = `OK`
- Changes: BREAKING 20 | DEPRECATION 4 | COMPATIBLE 78 | INFO 266 | INTERNAL 73

| 级别 | 规则 | 符号 | 说明 |
| --- | --- | --- | --- |
| BREAKING | R05 | click.core.Context.forward | click.core.Context.forward: new required parameter '__cmd' |
| BREAKING | R05 | click.core.Context.invoke | click.core.Context.invoke: new required parameter '__callback' |
| BREAKING | R02 | click.core.DEPRECATED_HELP_NOTICE | attribute 'click.core.DEPRECATED_HELP_NOTICE' was removed |
| BREAKING | R02 | click.core.DEPRECATED_INVOKE_NOTICE | attribute 'click.core.DEPRECATED_INVOKE_NOTICE' was removed |
| BREAKING | R02 | click.core.Option.full_process_value | method 'click.core.Option.full_process_value' was removed |
| BREAKING | R02 | click.core.Parameter.full_process_value | method 'click.core.Parameter.full_process_value' was removed |
| BREAKING | R02 | click.core.SUBCOMMANDS_METAVAR | attribute 'click.core.SUBCOMMANDS_METAVAR' was removed |
| BREAKING | R02 | click.core.SUBCOMMAND_METAVAR | attribute 'click.core.SUBCOMMAND_METAVAR' was removed |
| BREAKING | R02 | click.core.fast_exit | function 'click.core.fast_exit' was removed |
| BREAKING | R02 | click.core.invoke_param_callback | function 'click.core.invoke_param_callback' was removed |
| BREAKING | R02 | click.disable_unicode_literals_warning | attribute 'click.disable_unicode_literals_warning' was removed |
| BREAKING | R10 | click.formatting.HelpFormatter.write_usage | click.formatting.HelpFormatter.write_usage: default of 'prefix' changed "'Usage: '" -> 'None' |
| BREAKING | R06 | click.parser.Argument | click.parser.Argument: parameter 'obj' became required (default removed) |
| BREAKING | R06 | click.parser.Option | click.parser.Option: parameter 'obj' became required (default removed) |
| BREAKING | R06 | click.parser.OptionParser.add_argument | click.parser.OptionParser.add_argument: parameter 'obj' became required (default removed) |
| BREAKING | R06 | click.parser.OptionParser.add_option | click.parser.OptionParser.add_option: parameter 'obj' became required (default removed) |
| BREAKING | R10 | click.termui.pause | click.termui.pause: default of 'info' changed "'Press any key to continue ...'" -> 'None' |
| BREAKING | R10 | click.testing.CliRunner | click.testing.CliRunner: default of 'charset' changed 'None' -> "'utf-8'" |
| BREAKING | R05 | click.testing.Result | click.testing.Result: new required parameter 'return_value' |
| BREAKING | R02 | click.utils.echo_native_types | attribute 'click.utils.echo_native_types' was removed |
| DEPRECATION | R11 | click.core.MultiCommand.resultcallback | method 'click.core.MultiCommand.resultcallback' is now deprecated: symbol marked as deprecated |
| DEPRECATION | R11 | click.core.Parameter | class 'click.core.Parameter' is now deprecated: symbol marked as deprecated |
| DEPRECATION | R11 | click.termui.get_terminal_size | function 'click.termui.get_terminal_size' is now deprecated: symbol marked as deprecated |
| DEPRECATION | R11 | click.utils.get_os_args | function 'click.utils.get_os_args' is now deprecated: symbol marked as deprecated |
| COMPATIBLE | R12 | click.core.BaseCommand.shell_complete | new public method 'click.core.BaseCommand.shell_complete' |
| COMPATIBLE | R12 | click.core.BaseCommand.to_info_dict | new public method 'click.core.BaseCommand.to_info_dict' |
| COMPATIBLE | R12 | click.core.Command.shell_complete | new public method 'click.core.Command.shell_complete' |
| COMPATIBLE | R12 | click.core.Command.to_info_dict | new public method 'click.core.Command.to_info_dict' |
| COMPATIBLE | R13 | click.core.Context.forward | click.core.Context.forward: new optional parameter '*args' |
| COMPATIBLE | R12 | click.core.Context.get_parameter_source | new public method 'click.core.Context.get_parameter_source' |
| COMPATIBLE | R13 | click.core.Context.invoke | click.core.Context.invoke: new optional parameter '*args' |
| COMPATIBLE | R13 | click.core.Context.lookup_default | click.core.Context.lookup_default: new optional parameter 'call' |
| COMPATIBLE | R12 | click.core.Context.set_parameter_source | new public method 'click.core.Context.set_parameter_source' |
| COMPATIBLE | R12 | click.core.Context.to_info_dict | new public method 'click.core.Context.to_info_dict' |
| COMPATIBLE | R12 | click.core.Context.with_resource | new public method 'click.core.Context.with_resource' |
| COMPATIBLE | R12 | click.core.F | new public attribute 'click.core.F' |
| COMPATIBLE | R12 | click.core.MultiCommand.result_callback | new public method 'click.core.MultiCommand.result_callback' |
| COMPATIBLE | R12 | click.core.MultiCommand.shell_complete | new public method 'click.core.MultiCommand.shell_complete' |
| COMPATIBLE | R12 | click.core.MultiCommand.to_info_dict | new public method 'click.core.MultiCommand.to_info_dict' |
| COMPATIBLE | R13 | click.core.Option | click.core.Option: new optional parameter 'prompt_required' |
| COMPATIBLE | R13 | click.core.Option.get_default | click.core.Option.get_default: new optional parameter 'call' |
| COMPATIBLE | R12 | click.core.Option.to_info_dict | new public method 'click.core.Option.to_info_dict' |
| COMPATIBLE | R13 | click.core.Parameter | click.core.Parameter: new optional parameter 'multiple' |
| COMPATIBLE | R13 | click.core.Parameter | click.core.Parameter: new optional parameter 'shell_complete' |
| COMPATIBLE | R13 | click.core.Parameter.get_default | click.core.Parameter.get_default: new optional parameter 'call' |
| COMPATIBLE | R12 | click.core.Parameter.shell_complete | new public method 'click.core.Parameter.shell_complete' |
| COMPATIBLE | R12 | click.core.Parameter.to_info_dict | new public method 'click.core.Parameter.to_info_dict' |
| COMPATIBLE | R12 | click.core.ParameterSource | new public class 'click.core.ParameterSource' |
| COMPATIBLE | R12 | click.core.V | new public attribute 'click.core.V' |
| COMPATIBLE | R12 | click.decorators.F | new public attribute 'click.decorators.F' |
| COMPATIBLE | R12 | click.decorators.FC | new public attribute 'click.decorators.FC' |
| COMPATIBLE | R12 | click.decorators.pass_meta_key | new public function 'click.decorators.pass_meta_key' |
| COMPATIBLE | R13 | click.decorators.version_option | click.decorators.version_option: new optional parameter 'package_name' |
| COMPATIBLE | R13 | click.decorators.version_option | click.decorators.version_option: new optional parameter 'prog_name' |
| COMPATIBLE | R13 | click.decorators.version_option | click.decorators.version_option: new optional parameter 'message' |
| COMPATIBLE | R12 | click.parser.V | new public attribute 'click.parser.V' |
| COMPATIBLE | R12 | click.shell_completion | new public module 'click.shell_completion' |
| COMPATIBLE | R12 | click.shell_completion.BashComplete | new public class 'click.shell_completion.BashComplete' |
| COMPATIBLE | R12 | click.shell_completion.BashComplete.format_completion | new public method 'click.shell_completion.BashComplete.format_completion' |
| COMPATIBLE | R12 | click.shell_completion.BashComplete.get_completion_args | new public method 'click.shell_completion.BashComplete.get_completion_args' |
| COMPATIBLE | R12 | click.shell_completion.BashComplete.source | new public method 'click.shell_completion.BashComplete.source' |
| COMPATIBLE | R12 | click.shell_completion.CompletionItem | new public class 'click.shell_completion.CompletionItem' |
| COMPATIBLE | R12 | click.shell_completion.FishComplete | new public class 'click.shell_completion.FishComplete' |
| COMPATIBLE | R12 | click.shell_completion.FishComplete.format_completion | new public method 'click.shell_completion.FishComplete.format_completion' |
| COMPATIBLE | R12 | click.shell_completion.FishComplete.get_completion_args | new public method 'click.shell_completion.FishComplete.get_completion_args' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete | new public class 'click.shell_completion.ShellComplete' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.complete | new public method 'click.shell_completion.ShellComplete.complete' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.format_completion | new public method 'click.shell_completion.ShellComplete.format_completion' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.func_name | new public property 'click.shell_completion.ShellComplete.func_name' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.get_completion_args | new public method 'click.shell_completion.ShellComplete.get_completion_args' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.get_completions | new public method 'click.shell_completion.ShellComplete.get_completions' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.source | new public method 'click.shell_completion.ShellComplete.source' |
| COMPATIBLE | R12 | click.shell_completion.ShellComplete.source_vars | new public method 'click.shell_completion.ShellComplete.source_vars' |
| COMPATIBLE | R12 | click.shell_completion.ZshComplete | new public class 'click.shell_completion.ZshComplete' |
| COMPATIBLE | R12 | click.shell_completion.ZshComplete.format_completion | new public method 'click.shell_completion.ZshComplete.format_completion' |
| COMPATIBLE | R12 | click.shell_completion.ZshComplete.get_completion_args | new public method 'click.shell_completion.ZshComplete.get_completion_args' |
| COMPATIBLE | R12 | click.shell_completion.add_completion_class | new public function 'click.shell_completion.add_completion_class' |
| COMPATIBLE | R12 | click.shell_completion.get_completion_class | new public function 'click.shell_completion.get_completion_class' |
| COMPATIBLE | R12 | click.shell_completion.shell_complete | new public function 'click.shell_completion.shell_complete' |
| COMPATIBLE | R12 | click.termui.V | new public attribute 'click.termui.V' |
| COMPATIBLE | R13 | click.termui.progressbar | click.termui.progressbar: new optional parameter 'update_min_steps' |
| COMPATIBLE | R13 | click.termui.style | click.termui.style: new optional parameter 'overline' |
| COMPATIBLE | R13 | click.termui.style | click.termui.style: new optional parameter 'italic' |
| COMPATIBLE | R13 | click.termui.style | click.termui.style: new optional parameter 'strikethrough' |
| COMPATIBLE | R13 | click.testing.CliRunner.isolated_filesystem | click.testing.CliRunner.isolated_filesystem: new optional parameter 'temp_dir' |
| COMPATIBLE | R12 | click.testing.EchoingStdin.read1 | new public method 'click.testing.EchoingStdin.read1' |
| COMPATIBLE | R12 | click.types.Choice.shell_complete | new public method 'click.types.Choice.shell_complete' |
| COMPATIBLE | R12 | click.types.Choice.to_info_dict | new public method 'click.types.Choice.to_info_dict' |
| COMPATIBLE | R12 | click.types.DateTime.to_info_dict | new public method 'click.types.DateTime.to_info_dict' |
| COMPATIBLE | R12 | click.types.File.shell_complete | new public method 'click.types.File.shell_complete' |
| COMPATIBLE | R12 | click.types.File.to_info_dict | new public method 'click.types.File.to_info_dict' |
| COMPATIBLE | R13 | click.types.FloatRange | click.types.FloatRange: new optional parameter 'min_open' |
| COMPATIBLE | R13 | click.types.FloatRange | click.types.FloatRange: new optional parameter 'max_open' |
| COMPATIBLE | R12 | click.types.FuncParamType.to_info_dict | new public method 'click.types.FuncParamType.to_info_dict' |
| COMPATIBLE | R13 | click.types.IntRange | click.types.IntRange: new optional parameter 'min_open' |
| COMPATIBLE | R13 | click.types.IntRange | click.types.IntRange: new optional parameter 'max_open' |
| COMPATIBLE | R12 | click.types.ParamType.shell_complete | new public method 'click.types.ParamType.shell_complete' |
| COMPATIBLE | R12 | click.types.ParamType.to_info_dict | new public method 'click.types.ParamType.to_info_dict' |
| COMPATIBLE | R12 | click.types.Path.shell_complete | new public method 'click.types.Path.shell_complete' |
| COMPATIBLE | R12 | click.types.Path.to_info_dict | new public method 'click.types.Path.to_info_dict' |
| COMPATIBLE | R12 | click.types.Tuple.to_info_dict | new public method 'click.types.Tuple.to_info_dict' |
| COMPATIBLE | R12 | click.utils.F | new public attribute 'click.utils.F' |
| INFO | R14 | click.core.Argument | click.core.Argument: type annotations changed |
| INFO | R14 | click.core.Argument.add_to_parser | click.core.Argument.add_to_parser: type annotations changed |
| INFO | R14 | click.core.Argument.get_error_hint | click.core.Argument.get_error_hint: type annotations changed |
| INFO | R14 | click.core.Argument.get_usage_pieces | click.core.Argument.get_usage_pieces: type annotations changed |
| INFO | R14 | click.core.Argument.human_readable_name | click.core.Argument.human_readable_name: type annotations changed |
| INFO | R14 | click.core.Argument.make_metavar | click.core.Argument.make_metavar: type annotations changed |
| INFO | R14 | click.core.BaseCommand | click.core.BaseCommand: type annotations changed |
| INFO | R14 | click.core.BaseCommand.__call__ | click.core.BaseCommand.__call__: type annotations changed |
| INFO | R14 | click.core.BaseCommand.__repr__ | click.core.BaseCommand.__repr__: type annotations changed |
| INFO | R14 | click.core.BaseCommand.get_help | click.core.BaseCommand.get_help: type annotations changed |
| INFO | R14 | click.core.BaseCommand.get_usage | click.core.BaseCommand.get_usage: type annotations changed |
| INFO | R14 | click.core.BaseCommand.invoke | click.core.BaseCommand.invoke: type annotations changed |
| INFO | R14 | click.core.BaseCommand.main | click.core.BaseCommand.main: type annotations changed |
| INFO | R14 | click.core.BaseCommand.make_context | click.core.BaseCommand.make_context: type annotations changed |
| INFO | R14 | click.core.BaseCommand.parse_args | click.core.BaseCommand.parse_args: type annotations changed |
| INFO | R14 | click.core.Command | click.core.Command: type annotations changed |
| INFO | R14 | click.core.Command.collect_usage_pieces | click.core.Command.collect_usage_pieces: type annotations changed |
| INFO | R14 | click.core.Command.format_epilog | click.core.Command.format_epilog: type annotations changed |
| INFO | R14 | click.core.Command.format_help | click.core.Command.format_help: type annotations changed |
| INFO | R14 | click.core.Command.format_help_text | click.core.Command.format_help_text: type annotations changed |
| INFO | R14 | click.core.Command.format_options | click.core.Command.format_options: type annotations changed |
| INFO | R14 | click.core.Command.format_usage | click.core.Command.format_usage: type annotations changed |
| INFO | R14 | click.core.Command.get_help | click.core.Command.get_help: type annotations changed |
| INFO | R14 | click.core.Command.get_help_option | click.core.Command.get_help_option: type annotations changed |
| INFO | R14 | click.core.Command.get_help_option_names | click.core.Command.get_help_option_names: type annotations changed |
| INFO | R14 | click.core.Command.get_params | click.core.Command.get_params: type annotations changed |
| INFO | R14 | click.core.Command.get_short_help_str | click.core.Command.get_short_help_str: type annotations changed |
| INFO | R14 | click.core.Command.get_usage | click.core.Command.get_usage: type annotations changed |
| INFO | R14 | click.core.Command.invoke | click.core.Command.invoke: type annotations changed |
| INFO | R14 | click.core.Command.make_parser | click.core.Command.make_parser: type annotations changed |
| INFO | R14 | click.core.Command.parse_args | click.core.Command.parse_args: type annotations changed |
| INFO | R14 | click.core.CommandCollection | click.core.CommandCollection: type annotations changed |
| INFO | R14 | click.core.CommandCollection.add_source | click.core.CommandCollection.add_source: type annotations changed |
| INFO | R14 | click.core.CommandCollection.get_command | click.core.CommandCollection.get_command: type annotations changed |
| INFO | R14 | click.core.CommandCollection.list_commands | click.core.CommandCollection.list_commands: type annotations changed |
| INFO | R14 | click.core.Context | click.core.Context: type annotations changed |
| INFO | R14 | click.core.Context.__enter__ | click.core.Context.__enter__: type annotations changed |
| INFO | R14 | click.core.Context.abort | click.core.Context.abort: type annotations changed |
| INFO | R14 | click.core.Context.call_on_close | click.core.Context.call_on_close: type annotations changed |
| INFO | R14 | click.core.Context.close | click.core.Context.close: type annotations changed |
| INFO | R14 | click.core.Context.command_path | click.core.Context.command_path: type annotations changed |
| INFO | R14 | click.core.Context.ensure_object | click.core.Context.ensure_object: type annotations changed |
| INFO | R14 | click.core.Context.exit | click.core.Context.exit: type annotations changed |
| INFO | R14 | click.core.Context.fail | click.core.Context.fail: type annotations changed |
| INFO | R14 | click.core.Context.find_object | click.core.Context.find_object: type annotations changed |
| INFO | R14 | click.core.Context.find_root | click.core.Context.find_root: type annotations changed |
| INFO | R14 | click.core.Context.forward | click.core.Context.forward: type annotations changed |
| INFO | R14 | click.core.Context.get_help | click.core.Context.get_help: type annotations changed |
| INFO | R14 | click.core.Context.get_usage | click.core.Context.get_usage: type annotations changed |
| INFO | R14 | click.core.Context.invoke | click.core.Context.invoke: type annotations changed |
| INFO | R14 | click.core.Context.lookup_default | click.core.Context.lookup_default: type annotations changed |
| INFO | R14 | click.core.Context.make_formatter | click.core.Context.make_formatter: type annotations changed |
| INFO | R14 | click.core.Context.meta | click.core.Context.meta: type annotations changed |
| INFO | R14 | click.core.Context.scope | click.core.Context.scope: type annotations changed |
| INFO | R14 | click.core.Group | click.core.Group: type annotations changed |
| INFO | R14 | click.core.Group.add_command | click.core.Group.add_command: type annotations changed |
| INFO | R14 | click.core.Group.command | click.core.Group.command: type annotations changed |
| INFO | R14 | click.core.Group.get_command | click.core.Group.get_command: type annotations changed |
| INFO | R14 | click.core.Group.group | click.core.Group.group: type annotations changed |
| INFO | R14 | click.core.Group.list_commands | click.core.Group.list_commands: type annotations changed |
| INFO | R14 | click.core.MultiCommand | click.core.MultiCommand: type annotations changed |
| INFO | R14 | click.core.MultiCommand.collect_usage_pieces | click.core.MultiCommand.collect_usage_pieces: type annotations changed |
| INFO | R14 | click.core.MultiCommand.format_commands | click.core.MultiCommand.format_commands: type annotations changed |
| INFO | R14 | click.core.MultiCommand.format_options | click.core.MultiCommand.format_options: type annotations changed |
| INFO | R14 | click.core.MultiCommand.get_command | click.core.MultiCommand.get_command: type annotations changed |
| INFO | R14 | click.core.MultiCommand.invoke | click.core.MultiCommand.invoke: type annotations changed |
| INFO | R14 | click.core.MultiCommand.list_commands | click.core.MultiCommand.list_commands: type annotations changed |
| INFO | R14 | click.core.MultiCommand.parse_args | click.core.MultiCommand.parse_args: type annotations changed |
| INFO | R14 | click.core.MultiCommand.resolve_command | click.core.MultiCommand.resolve_command: type annotations changed |
| INFO | R14 | click.core.MultiCommand.resultcallback | click.core.MultiCommand.resultcallback: type annotations changed |
| INFO | R14 | click.core.Option | click.core.Option: type annotations changed |
| INFO | R14 | click.core.Option.add_to_parser | click.core.Option.add_to_parser: type annotations changed |
| INFO | R14 | click.core.Option.consume_value | click.core.Option.consume_value: type annotations changed |
| INFO | R14 | click.core.Option.get_default | click.core.Option.get_default: type annotations changed |
| INFO | R14 | click.core.Option.get_help_record | click.core.Option.get_help_record: type annotations changed |
| INFO | R14 | click.core.Option.prompt_for_value | click.core.Option.prompt_for_value: type annotations changed |
| INFO | R14 | click.core.Option.resolve_envvar_value | click.core.Option.resolve_envvar_value: type annotations changed |
| INFO | R14 | click.core.Option.value_from_envvar | click.core.Option.value_from_envvar: type annotations changed |
| INFO | R14 | click.core.Parameter | click.core.Parameter: type annotations changed |
| INFO | R14 | click.core.Parameter.__repr__ | click.core.Parameter.__repr__: type annotations changed |
| INFO | R14 | click.core.Parameter.add_to_parser | click.core.Parameter.add_to_parser: type annotations changed |
| INFO | R14 | click.core.Parameter.consume_value | click.core.Parameter.consume_value: type annotations changed |
| INFO | R14 | click.core.Parameter.get_default | click.core.Parameter.get_default: type annotations changed |
| INFO | R14 | click.core.Parameter.get_error_hint | click.core.Parameter.get_error_hint: type annotations changed |
| INFO | R14 | click.core.Parameter.get_help_record | click.core.Parameter.get_help_record: type annotations changed |
| INFO | R14 | click.core.Parameter.get_usage_pieces | click.core.Parameter.get_usage_pieces: type annotations changed |
| INFO | R14 | click.core.Parameter.handle_parse_result | click.core.Parameter.handle_parse_result: type annotations changed |
| INFO | R14 | click.core.Parameter.human_readable_name | click.core.Parameter.human_readable_name: type annotations changed |
| INFO | R14 | click.core.Parameter.make_metavar | click.core.Parameter.make_metavar: type annotations changed |
| INFO | R14 | click.core.Parameter.process_value | click.core.Parameter.process_value: type annotations changed |
| INFO | R14 | click.core.Parameter.resolve_envvar_value | click.core.Parameter.resolve_envvar_value: type annotations changed |
| INFO | R14 | click.core.Parameter.type_cast_value | click.core.Parameter.type_cast_value: type annotations changed |
| INFO | R14 | click.core.Parameter.value_from_envvar | click.core.Parameter.value_from_envvar: type annotations changed |
| INFO | R14 | click.core.Parameter.value_is_missing | click.core.Parameter.value_is_missing: type annotations changed |
| INFO | R14 | click.core.augment_usage_errors | click.core.augment_usage_errors: type annotations changed |
| INFO | R14 | click.core.batch | click.core.batch: type annotations changed |
| INFO | R14 | click.core.iter_params_for_processing | click.core.iter_params_for_processing: type annotations changed |
| INFO | R14 | click.decorators.argument | click.decorators.argument: type annotations changed |
| INFO | R14 | click.decorators.command | click.decorators.command: type annotations changed |
| INFO | R14 | click.decorators.confirmation_option | click.decorators.confirmation_option: parameter '**attrs' renamed to '**kwargs' (not caller-visible) |
| INFO | R14 | click.decorators.confirmation_option | click.decorators.confirmation_option: type annotations changed |
| INFO | R14 | click.decorators.group | click.decorators.group: type annotations changed |
| INFO | R14 | click.decorators.help_option | click.decorators.help_option: parameter '**attrs' renamed to '**kwargs' (not caller-visible) |
| INFO | R14 | click.decorators.help_option | click.decorators.help_option: type annotations changed |
| INFO | R14 | click.decorators.make_pass_decorator | click.decorators.make_pass_decorator: type annotations changed |
| INFO | R14 | click.decorators.option | click.decorators.option: type annotations changed |
| INFO | R14 | click.decorators.pass_context | click.decorators.pass_context: type annotations changed |
| INFO | R14 | click.decorators.pass_obj | click.decorators.pass_obj: type annotations changed |
| INFO | R14 | click.decorators.password_option | click.decorators.password_option: parameter '**attrs' renamed to '**kwargs' (not caller-visible) |
| INFO | R14 | click.decorators.password_option | click.decorators.password_option: type annotations changed |
| INFO | R14 | click.decorators.version_option | click.decorators.version_option: parameter '**attrs' renamed to '**kwargs' (not caller-visible) |
| INFO | R14 | click.decorators.version_option | click.decorators.version_option: type annotations changed |
| INFO | R14 | click.exceptions.BadArgumentUsage | click.exceptions.BadArgumentUsage: type annotations changed |
| INFO | R14 | click.exceptions.BadOptionUsage | click.exceptions.BadOptionUsage: type annotations changed |
| INFO | R14 | click.exceptions.BadParameter | click.exceptions.BadParameter: type annotations changed |
| INFO | R14 | click.exceptions.BadParameter.format_message | click.exceptions.BadParameter.format_message: type annotations changed |
| INFO | R14 | click.exceptions.ClickException | click.exceptions.ClickException: type annotations changed |
| INFO | R14 | click.exceptions.ClickException.__str__ | click.exceptions.ClickException.__str__: type annotations changed |
| INFO | R14 | click.exceptions.ClickException.format_message | click.exceptions.ClickException.format_message: type annotations changed |
| INFO | R14 | click.exceptions.ClickException.show | click.exceptions.ClickException.show: type annotations changed |
| INFO | R14 | click.exceptions.Exit | click.exceptions.Exit: type annotations changed |
| INFO | R14 | click.exceptions.FileError | click.exceptions.FileError: type annotations changed |
| INFO | R14 | click.exceptions.FileError.format_message | click.exceptions.FileError.format_message: type annotations changed |
| INFO | R14 | click.exceptions.MissingParameter | click.exceptions.MissingParameter: type annotations changed |
| INFO | R14 | click.exceptions.MissingParameter.__str__ | click.exceptions.MissingParameter.__str__: type annotations changed |
| INFO | R14 | click.exceptions.MissingParameter.format_message | click.exceptions.MissingParameter.format_message: type annotations changed |
| INFO | R14 | click.exceptions.NoSuchOption | click.exceptions.NoSuchOption: type annotations changed |
| INFO | R14 | click.exceptions.NoSuchOption.format_message | click.exceptions.NoSuchOption.format_message: type annotations changed |
| INFO | R14 | click.exceptions.UsageError | click.exceptions.UsageError: type annotations changed |
| INFO | R14 | click.exceptions.UsageError.show | click.exceptions.UsageError.show: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter | click.formatting.HelpFormatter: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.dedent | click.formatting.HelpFormatter.dedent: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.getvalue | click.formatting.HelpFormatter.getvalue: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.indent | click.formatting.HelpFormatter.indent: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.indentation | click.formatting.HelpFormatter.indentation: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.section | click.formatting.HelpFormatter.section: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write | click.formatting.HelpFormatter.write: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write_dl | click.formatting.HelpFormatter.write_dl: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write_heading | click.formatting.HelpFormatter.write_heading: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write_paragraph | click.formatting.HelpFormatter.write_paragraph: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write_text | click.formatting.HelpFormatter.write_text: type annotations changed |
| INFO | R14 | click.formatting.HelpFormatter.write_usage | click.formatting.HelpFormatter.write_usage: type annotations changed |
| INFO | R14 | click.formatting.iter_rows | click.formatting.iter_rows: type annotations changed |
| INFO | R14 | click.formatting.join_options | click.formatting.join_options: type annotations changed |
| INFO | R14 | click.formatting.measure_table | click.formatting.measure_table: type annotations changed |
| INFO | R14 | click.formatting.wrap_text | click.formatting.wrap_text: type annotations changed |
| INFO | R14 | click.globals.get_current_context | click.globals.get_current_context: type annotations changed |
| INFO | R14 | click.globals.pop_context | click.globals.pop_context: type annotations changed |
| INFO | R14 | click.globals.push_context | click.globals.push_context: type annotations changed |
| INFO | R14 | click.globals.resolve_color_default | click.globals.resolve_color_default: type annotations changed |
| INFO | R14 | click.parser.Argument | click.parser.Argument: type annotations changed |
| INFO | R14 | click.parser.Argument.process | click.parser.Argument.process: type annotations changed |
| INFO | R14 | click.parser.Option | click.parser.Option: type annotations changed |
| INFO | R14 | click.parser.Option.process | click.parser.Option.process: type annotations changed |
| INFO | R14 | click.parser.Option.takes_value | click.parser.Option.takes_value: type annotations changed |
| INFO | R14 | click.parser.OptionParser | click.parser.OptionParser: type annotations changed |
| INFO | R14 | click.parser.OptionParser.add_argument | click.parser.OptionParser.add_argument: type annotations changed |
| INFO | R14 | click.parser.OptionParser.add_option | click.parser.OptionParser.add_option: type annotations changed |
| INFO | R14 | click.parser.OptionParser.parse_args | click.parser.OptionParser.parse_args: type annotations changed |
| INFO | R14 | click.parser.ParsingState | click.parser.ParsingState: type annotations changed |
| INFO | R14 | click.parser.normalize_opt | click.parser.normalize_opt: type annotations changed |
| INFO | R14 | click.parser.split_arg_string | click.parser.split_arg_string: type annotations changed |
| INFO | R14 | click.parser.split_opt | click.parser.split_opt: type annotations changed |
| INFO | R14 | click.termui.clear | click.termui.clear: type annotations changed |
| INFO | R14 | click.termui.confirm | click.termui.confirm: type annotations changed |
| INFO | R14 | click.termui.echo_via_pager | click.termui.echo_via_pager: type annotations changed |
| INFO | R14 | click.termui.edit | click.termui.edit: type annotations changed |
| INFO | R14 | click.termui.get_terminal_size | click.termui.get_terminal_size: type annotations changed |
| INFO | R14 | click.termui.getchar | click.termui.getchar: type annotations changed |
| INFO | R14 | click.termui.hidden_prompt_func | click.termui.hidden_prompt_func: type annotations changed |
| INFO | R14 | click.termui.launch | click.termui.launch: type annotations changed |
| INFO | R14 | click.termui.pause | click.termui.pause: type annotations changed |
| INFO | R14 | click.termui.progressbar | click.termui.progressbar: type annotations changed |
| INFO | R14 | click.termui.prompt | click.termui.prompt: type annotations changed |
| INFO | R14 | click.termui.raw_terminal | click.termui.raw_terminal: type annotations changed |
| INFO | R14 | click.termui.secho | click.termui.secho: type annotations changed |
| INFO | R14 | click.termui.style | click.termui.style: type annotations changed |
| INFO | R14 | click.termui.unstyle | click.termui.unstyle: type annotations changed |
| INFO | R14 | click.testing.CliRunner | click.testing.CliRunner: type annotations changed |
| INFO | R14 | click.testing.CliRunner.get_default_prog_name | click.testing.CliRunner.get_default_prog_name: type annotations changed |
| INFO | R14 | click.testing.CliRunner.invoke | click.testing.CliRunner.invoke: type annotations changed |
| INFO | R14 | click.testing.CliRunner.isolated_filesystem | click.testing.CliRunner.isolated_filesystem: type annotations changed |
| INFO | R14 | click.testing.CliRunner.isolation | click.testing.CliRunner.isolation: type annotations changed |
| INFO | R14 | click.testing.CliRunner.make_env | click.testing.CliRunner.make_env: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin | click.testing.EchoingStdin: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin.__iter__ | click.testing.EchoingStdin.__iter__: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin.__repr__ | click.testing.EchoingStdin.__repr__: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin.read | click.testing.EchoingStdin.read: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin.readline | click.testing.EchoingStdin.readline: type annotations changed |
| INFO | R14 | click.testing.EchoingStdin.readlines | click.testing.EchoingStdin.readlines: type annotations changed |
| INFO | R14 | click.testing.Result | click.testing.Result: type annotations changed |
| INFO | R14 | click.testing.Result.__repr__ | click.testing.Result.__repr__: type annotations changed |
| INFO | R14 | click.testing.Result.output | click.testing.Result.output: type annotations changed |
| INFO | R14 | click.testing.Result.stderr | click.testing.Result.stderr: type annotations changed |
| INFO | R14 | click.testing.Result.stdout | click.testing.Result.stdout: type annotations changed |
| INFO | R14 | click.testing.make_input_stream | click.testing.make_input_stream: type annotations changed |
| INFO | R14 | click.types.BoolParamType.__repr__ | click.types.BoolParamType.__repr__: type annotations changed |
| INFO | R14 | click.types.BoolParamType.convert | click.types.BoolParamType.convert: type annotations changed |
| INFO | R14 | click.types.Choice | click.types.Choice: type annotations changed |
| INFO | R14 | click.types.Choice.__repr__ | click.types.Choice.__repr__: type annotations changed |
| INFO | R14 | click.types.Choice.convert | click.types.Choice.convert: type annotations changed |
| INFO | R14 | click.types.Choice.get_metavar | click.types.Choice.get_metavar: type annotations changed |
| INFO | R14 | click.types.Choice.get_missing_message | click.types.Choice.get_missing_message: type annotations changed |
| INFO | R14 | click.types.CompositeParamType.arity | click.types.CompositeParamType.arity: type annotations changed |
| INFO | R14 | click.types.DateTime | click.types.DateTime: type annotations changed |
| INFO | R14 | click.types.DateTime.__repr__ | click.types.DateTime.__repr__: type annotations changed |
| INFO | R14 | click.types.DateTime.convert | click.types.DateTime.convert: type annotations changed |
| INFO | R14 | click.types.DateTime.get_metavar | click.types.DateTime.get_metavar: type annotations changed |
| INFO | R14 | click.types.File | click.types.File: type annotations changed |
| INFO | R14 | click.types.File.convert | click.types.File.convert: type annotations changed |
| INFO | R14 | click.types.File.resolve_lazy_flag | click.types.File.resolve_lazy_flag: type annotations changed |
| INFO | R14 | click.types.FloatParamType.__repr__ | click.types.FloatParamType.__repr__: type annotations changed |
| INFO | R14 | click.types.FloatParamType.convert | click.types.FloatParamType.convert: type annotations changed |
| INFO | R14 | click.types.FloatRange | click.types.FloatRange: type annotations changed |
| INFO | R14 | click.types.FloatRange.__repr__ | click.types.FloatRange.__repr__: type annotations changed |
| INFO | R14 | click.types.FloatRange.convert | click.types.FloatRange.convert: type annotations changed |
| INFO | R14 | click.types.FuncParamType | click.types.FuncParamType: type annotations changed |
| INFO | R14 | click.types.FuncParamType.convert | click.types.FuncParamType.convert: type annotations changed |
| INFO | R14 | click.types.IntParamType.__repr__ | click.types.IntParamType.__repr__: type annotations changed |
| INFO | R14 | click.types.IntParamType.convert | click.types.IntParamType.convert: type annotations changed |
| INFO | R14 | click.types.IntRange | click.types.IntRange: type annotations changed |
| INFO | R14 | click.types.IntRange.__repr__ | click.types.IntRange.__repr__: type annotations changed |
| INFO | R14 | click.types.IntRange.convert | click.types.IntRange.convert: type annotations changed |
| INFO | R14 | click.types.ParamType.__call__ | click.types.ParamType.__call__: type annotations changed |
| INFO | R14 | click.types.ParamType.convert | click.types.ParamType.convert: type annotations changed |
| INFO | R14 | click.types.ParamType.fail | click.types.ParamType.fail: type annotations changed |
| INFO | R14 | click.types.ParamType.get_metavar | click.types.ParamType.get_metavar: type annotations changed |
| INFO | R14 | click.types.ParamType.get_missing_message | click.types.ParamType.get_missing_message: type annotations changed |
| INFO | R14 | click.types.ParamType.split_envvar_value | click.types.ParamType.split_envvar_value: type annotations changed |
| INFO | R14 | click.types.Path | click.types.Path: type annotations changed |
| INFO | R14 | click.types.Path.coerce_path_result | click.types.Path.coerce_path_result: type annotations changed |
| INFO | R14 | click.types.Path.convert | click.types.Path.convert: type annotations changed |
| INFO | R14 | click.types.StringParamType.__repr__ | click.types.StringParamType.__repr__: type annotations changed |
| INFO | R14 | click.types.StringParamType.convert | click.types.StringParamType.convert: type annotations changed |
| INFO | R14 | click.types.Tuple | click.types.Tuple: type annotations changed |
| INFO | R14 | click.types.Tuple.arity | click.types.Tuple.arity: type annotations changed |
| INFO | R14 | click.types.Tuple.convert | click.types.Tuple.convert: type annotations changed |
| INFO | R14 | click.types.Tuple.name | click.types.Tuple.name: type annotations changed |
| INFO | R14 | click.types.UUIDParameterType.__repr__ | click.types.UUIDParameterType.__repr__: type annotations changed |
| INFO | R14 | click.types.UUIDParameterType.convert | click.types.UUIDParameterType.convert: type annotations changed |
| INFO | R14 | click.types.UnprocessedParamType.__repr__ | click.types.UnprocessedParamType.__repr__: type annotations changed |
| INFO | R14 | click.types.UnprocessedParamType.convert | click.types.UnprocessedParamType.convert: type annotations changed |
| INFO | R14 | click.types.convert_type | click.types.convert_type: type annotations changed |
| INFO | R14 | click.utils.KeepOpenFile | click.utils.KeepOpenFile: type annotations changed |
| INFO | R14 | click.utils.KeepOpenFile.__enter__ | click.utils.KeepOpenFile.__enter__: type annotations changed |
| INFO | R14 | click.utils.KeepOpenFile.__iter__ | click.utils.KeepOpenFile.__iter__: type annotations changed |
| INFO | R14 | click.utils.KeepOpenFile.__repr__ | click.utils.KeepOpenFile.__repr__: type annotations changed |
| INFO | R14 | click.utils.LazyFile | click.utils.LazyFile: type annotations changed |
| INFO | R14 | click.utils.LazyFile.__enter__ | click.utils.LazyFile.__enter__: type annotations changed |
| INFO | R14 | click.utils.LazyFile.__iter__ | click.utils.LazyFile.__iter__: type annotations changed |
| INFO | R14 | click.utils.LazyFile.__repr__ | click.utils.LazyFile.__repr__: type annotations changed |
| INFO | R14 | click.utils.LazyFile.close | click.utils.LazyFile.close: type annotations changed |
| INFO | R14 | click.utils.LazyFile.close_intelligently | click.utils.LazyFile.close_intelligently: type annotations changed |
| INFO | R14 | click.utils.LazyFile.open | click.utils.LazyFile.open: type annotations changed |
| INFO | R14 | click.utils.PacifyFlushWrapper | click.utils.PacifyFlushWrapper: type annotations changed |
| INFO | R14 | click.utils.PacifyFlushWrapper.flush | click.utils.PacifyFlushWrapper.flush: type annotations changed |
| INFO | R14 | click.utils.echo | click.utils.echo: type annotations changed |
| INFO | R14 | click.utils.format_filename | click.utils.format_filename: type annotations changed |
| INFO | R14 | click.utils.get_app_dir | click.utils.get_app_dir: type annotations changed |
| INFO | R14 | click.utils.get_binary_stream | click.utils.get_binary_stream: type annotations changed |
| INFO | R14 | click.utils.get_os_args | click.utils.get_os_args: type annotations changed |
| INFO | R14 | click.utils.get_text_stream | click.utils.get_text_stream: type annotations changed |
| INFO | R14 | click.utils.make_default_short_help | click.utils.make_default_short_help: type annotations changed |
| INFO | R14 | click.utils.make_str | click.utils.make_str: type annotations changed |
| INFO | R14 | click.utils.open_file | click.utils.open_file: type annotations changed |
| INFO | R14 | click.utils.safecall | click.utils.safecall: type annotations changed |
