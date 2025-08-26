<?php
/**
 * @package     Joomla.Administrator
 * @subpackage  com_mipetition
 */

namespace Joomla\Component\Mipetition\Administrator\View\Signatures;

\defined('_JEXEC') or die;

use Joomla\CMS\MVC\View\HtmlView as BaseHtmlView;
use Joomla\CMS\Toolbar\ToolbarHelper;
use Joomla\CMS\Language\Text;

/**
 * View class for listing signatures.
 */
class HtmlView extends BaseHtmlView
{
    protected $items;

    public function display($tpl = null)
    {
        $this->items = $this->get('Items');

        ToolbarHelper::title(Text::_('COM_MIPETITION_SIGNATURES_TITLE'), 'envelope');

        parent::display($tpl);
    }
}
